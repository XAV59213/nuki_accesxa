from datetime import datetime, time
from zoneinfo import ZoneInfo
from custom_components.nuki_location.ical import parse_ics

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
