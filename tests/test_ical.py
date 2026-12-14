from datetime import UTC, datetime, time
from unittest.mock import patch
from zoneinfo import ZoneInfo
from custom_components.nuki_accesxa.ical import parse_ics

PARIS = ZoneInfo("Europe/Paris")
ICS = """BEGIN:VCALENDAR
VERSION:2.0
BEGIN:VEVENT
DTSTART;VALUE=DATE:20261220
DTEND;VALUE=DATE:20261225
SUMMARY:Reserved
UID:abc123@airbnb.com
DESCRIPTION:Reservation URL: https://www.airbnb.com/hosting/reservations/de
 tails/HMXXXX\\nPhone Number (Last 4 Digits): 1234
END:VEVENT
BEGIN:VEVENT
DTSTART;VALUE=DATE:20261230
DTEND;VALUE=DATE:20261231
SUMMARY:Airbnb (Not available)
UID:blocked@airbnb.com
END:VEVENT
BEGIN:VEVENT
DTSTART:20270105T150000Z
DTEND:20270108T090000Z
SUMMARY:CLOSED - Test
UID:b1@booking.com
END:VEVENT
BEGIN:VEVENT
DTSTART;TZID=Europe/Paris:20270110T140000
DTEND;TZID=Europe/Paris:20270112T100000
SUMMARY:Annulée
STATUS:CANCELLED
UID:c1
END:VEVENT
END:VCALENDAR
""".replace("\n", "\r\n")


def parse():
    return parse_ics(ICS, default_tz=PARIS, checkin=time(16, 0), checkout=time(10, 0),
                     ignore_patterns=("not available", "blocked"))


def test_filters_blocked_and_cancelled():
    assert [r.uid for r in parse()] == ["abc123@airbnb.com", "b1@booking.com"]


def test_date_only_gets_default_times_in_local_tz():
    r = parse()[0]
    assert r.start == datetime(2026, 12, 20, 16, 0, tzinfo=PARIS)
    assert r.end == datetime(2026, 12, 25, 10, 0, tzinfo=PARIS)


def test_utc_datetime_and_unfolding():
    r = parse()
    assert r[1].start.utcoffset().total_seconds() == 0
    assert "Phone Number" in r[0].description and "details/HMXXXX" in r[0].description


def test_repr_hides_personal_data():
    assert "Phone" not in repr(parse()[0]) and "Reserved" not in repr(parse()[0])


def test_garbage_input():
    assert parse_ics("n'importe quoi", default_tz=PARIS, checkin=time(16), checkout=time(10)) == []


def test_edge_cases_local_times_unknown_zone_missing_end_and_bad_dates():
    text = "\r\n".join([
        "BEGIN:VCALENDAR",
        "BEGIN:VEVENT", "DTSTART:20270201T150000", "DTEND:20270203T100000", "SUMMARY:Local", "UID:l1", "END:VEVENT",
        "BEGIN:VEVENT", "DTSTART;TZID=Mars/Olympus:20270205T150000", "DTEND;TZID=Mars/Olympus:20270206T100000",
        "SUMMARY:Unknown zone", "UID:z1", "END:VEVENT",
        "BEGIN:VEVENT", "DTSTART:20270210T150000Z", "SUMMARY:No end", "END:VEVENT",
        "BEGIN:VEVENT", "DTSTART:2027-02-12", "SUMMARY:Bad", "UID:b1", "END:VEVENT",
        "BEGIN:VEVENT", "SUMMARY:No start", "UID:n1", "END:VEVENT",
        "BEGIN:VEVENT", "DTSTART;VALUE=DATE:20270220", "STATUS:CANCELLED", "UID:c1", "END:VEVENT",
        "END:VCALENDAR",
    ])
    res = parse_ics(text, default_tz=PARIS, checkin=time(16), checkout=time(10))
    assert len(res) == 3
    local = res[0]
    assert local.start == datetime(2027, 2, 1, 15, tzinfo=PARIS)
    assert res[1].start.tzinfo == PARIS  # fuseau inconnu : fuseau par défaut
    no_end = res[2]
    assert (no_end.end - no_end.start).total_seconds() == 3600 and no_end.uid  # fin absente : une heure, uid calculé


def test_utc_instants_do_not_touch_the_timezone_database():
    """Un horaire en « Z » n'a besoin d'aucun fichier de fuseau : UTC fixe, aucun appel à ZoneInfo."""
    text = "\r\n".join(["BEGIN:VCALENDAR", "BEGIN:VEVENT", "DTSTART:20270210T150000Z", "DTEND:20270212T100000Z", "UID:u1", "END:VEVENT", "END:VCALENDAR"])
    with patch("custom_components.nuki_accesxa.ical.ZoneInfo", side_effect=AssertionError("ZoneInfo appelé")):
        res = parse_ics(text, default_tz=PARIS, checkin=time(16), checkout=time(10))
    assert res[0].start == datetime(2027, 2, 10, 15, tzinfo=UTC) and res[0].start.tzinfo is UTC


def test_named_zone_of_the_feed_is_applied():
    text = "\r\n".join(["BEGIN:VCALENDAR", "BEGIN:VEVENT", "DTSTART;TZID=Europe/Berlin:20270210T150000", "DTEND;TZID=Europe/Berlin:20270212T100000",
                         "UID:u2", "END:VEVENT", "END:VCALENDAR"])
    res = parse_ics(text, default_tz=PARIS, checkin=time(16), checkout=time(10))
    assert res[0].start == datetime(2027, 2, 10, 15, tzinfo=ZoneInfo("Europe/Berlin"))
