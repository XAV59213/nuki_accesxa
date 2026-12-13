"""Assistants de configuration et d'options : chaque étape et chaque erreur (couverture complète de config_flow)."""

from __future__ import annotations

from unittest.mock import patch

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.nuki_accesxa import config_flow
from custom_components.nuki_accesxa.const import DOMAIN

from .conftest import FAKE_TOKEN, LOCK_ID
from .test_ha_events import RENTAL
from .test_ha_household import _load, home
from .test_ha_setup import PROPERTY, make_entry

MENAGE = {"id": "dddddddd", "kind": "cleaning", "label": "Ménage", "weekdays": ["mon", "tue"],
          "time_from": "10:00", "time_until": "16:00", "notify": False}
PROFILE_FORM = {"kind": "cleaning", "label": "Ménage", "weekdays": ["mon"], "time_from": "08:00:00", "time_until": "18:00:00",
                "keep_code": False, "notify": False, "notify_member": False}


async def _menu(hass: HomeAssistant, entry, step: str, **pick):
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": step})
    if pick:
        flow = await hass.config_entries.options.async_configure(flow["flow_id"], pick)
    return flow


async def _configure(hass: HomeAssistant, flow, data):
    return await hass.config_entries.options.async_configure(flow["flow_id"], data)


# ------------------------------------------------------------------ libellés des serrures
async def test_lock_labels_show_opener_and_keypad(hass: HomeAssistant) -> None:
    devices = [
        {"smartlockId": 1, "name": "Portail", "type": 2, "config": {}},
        {"smartlockId": 2, "name": "Garage", "type": 4, "config": {"keypadPaired": True}},
        {"smartlockId": 3, "type": 4, "config": None},
        {"smartlockId": 4, "name": "Entrée", "type": 4, "config": {"keypad2Paired": True}},
    ]
    with patch("custom_components.nuki_accesxa.config_flow.NukiApi.async_get_smartlocks", return_value=devices):
        labels = await config_flow._fetch_locks(hass, "x")
    assert labels["1"].startswith("Portail (Opener) (")
    assert labels["2"] == "Garage (Keypad)" and labels["4"] == "Entrée (Keypad 2)"
    assert labels["3"].startswith("3 (")


# ------------------------------------------------------------------ configuration initiale : toutes les branches
async def test_config_flow_validates_every_property_and_profile(hass: HomeAssistant, fake_nuki) -> None:
    flow = hass.config_entries.flow
    result = await flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await flow.async_configure(result["flow_id"], {"token": FAKE_TOKEN})
    result = await flow.async_configure(result["flow_id"], {"residence_type": "primary"})
    result = await flow.async_configure(result["flow_id"], {"name": "Maison", "smartlock_ids": [], "create_days_before": 2})
    assert result["errors"] == {"smartlock_ids": "no_lock"}
    result = await flow.async_configure(result["flow_id"], {
        "name": "Maison", "smartlock_ids": [str(LOCK_ID)], "create_days_before": 2,
        "address": "1 rue de test", "location": {"latitude": 50.5, "longitude": 3.1}})
    assert result["step_id"] == "more"
    result = await flow.async_configure(result["flow_id"], {"next_step_id": "residence"})
    result = await flow.async_configure(result["flow_id"], {"residence_type": "primary"})
    same = {"name": "Maison", "smartlock_ids": [str(LOCK_ID)], "create_days_before": 2}
    result = await flow.async_configure(result["flow_id"], same)
    assert result["errors"] == {"name": "already_exists"}
    other = {**same, "name": "Annexe"}
    result = await flow.async_configure(result["flow_id"], other)
    assert result["errors"] == {"base": "lock_shared"}  # avertissement une fois…
    result = await flow.async_configure(result["flow_id"], other)  # … puis accepté
    assert result["step_id"] == "more"
    result = await flow.async_configure(result["flow_id"], {"next_step_id": "profile"})
    assert result["step_id"] == "profile"
    bad = await flow.async_configure(result["flow_id"], {**PROFILE_FORM, "property": "annexe", "members": ["person.papa"]})
    assert bad["errors"] == {"base": "members_family_only"}
    bad = await flow.async_configure(result["flow_id"], {**PROFILE_FORM, "property": "annexe", "time_until": "07:00:00"})
    assert bad["errors"] == {"base": "invalid_profile"}
    result = await flow.async_configure(result["flow_id"], {**PROFILE_FORM, "property": "annexe"})
    assert result["step_id"] == "more"
    result = await flow.async_configure(result["flow_id"], {"next_step_id": "finish"})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    maison, annexe = result["options"]["properties"]
    assert maison["location"] == {"latitude": 50.5, "longitude": 3.1} and maison["address"] == "1 rue de test"
    assert len(annexe["profiles"]) == 1 and maison["profiles"] == []
    assert fake_nuki.writes == []


# ------------------------------------------------------------------ fonctions de la maison principale
async def test_home_features_autolock_temp_and_vacation(hass: HomeAssistant, fake_nuki) -> None:
    entry = make_entry()
    await _load(hass, entry)
    flow = await _menu(hass, entry, "home_features", property="maison")
    assert flow["step_id"] == "home_features_menu"
    flow = await _configure(hass, flow, {"next_step_id": "care_autolock"})
    assert flow["step_id"] == "care_autolock"
    done = await _configure(hass, flow, {"autolock_delay_min": 20, "autolock_skip_visitors": False, "autolock_notify": True})
    assert done["type"] is FlowResultType.CREATE_ENTRY
    assert done["data"]["properties"][0]["autolock_delay_min"] == 20
    await hass.async_block_till_done()

    flow = await _menu(hass, entry, "home_features", property="maison")
    flow = await _configure(hass, flow, {"next_step_id": "care_temp"})
    assert flow["step_id"] == "care_temp"
    done = await _configure(hass, flow, {"temp_notify_use": False})
    assert done["data"]["properties"][0]["temp_notify_use"] is False
    await hass.async_block_till_done()

    flow = await _menu(hass, entry, "home_features", property="maison")
    flow = await _configure(hass, flow, {"next_step_id": "care_vacation"})
    assert flow["step_id"] == "care_vacation"
    done = await _configure(hass, flow, {"vacation_keep": [], "vacation_include_family": True, "vacation_notify": False})
    prop = done["data"]["properties"][0]
    assert "vacation_keep" not in prop and prop["vacation_include_family"] is True
    await hass.async_block_till_done()


# ------------------------------------------------------------------ logements
async def test_add_and_edit_property_keep_previous_settings(hass: HomeAssistant, fake_nuki, fake_calendars) -> None:
    fake_calendars.events["calendar.test"] = []
    primary = {**PROPERTY, "address": "1 rue de test", "location": {"latitude": 50.5, "longitude": 3.1},
               "calendar_entities": ["calendar.ancien"], "checkin_time": "16:00:00", "autolock_delay_min": 25}
    rental = {**RENTAL, "id": "gite", "name": "Gîte", "family_members": ["person.papa"]}
    entry = make_entry([primary, rental])
    await _load(hass, entry)

    flow = await _menu(hass, entry, "add_property", residence_type="primary")
    assert flow["step_id"] == "add_property_form"
    bad = await _configure(hass, flow, {"name": "Maison", "smartlock_ids": [str(LOCK_ID)], "create_days_before": 2})
    assert bad["errors"] == {"name": "already_exists"}
    hass.config_entries.options.async_abort(flow["flow_id"])

    flow = await _menu(hass, entry, "edit_property", property="maison")
    assert flow["step_id"] == "edit_property_form"
    location = next(k for k in flow["data_schema"].schema if k == "location")
    assert location.description["suggested_value"]["latitude"] == 50.5
    edit = {"name": "Maison", "smartlock_ids": [str(LOCK_ID)], "create_days_before": 3}
    assert (await _configure(hass, flow, edit))["errors"] == {"base": "lock_shared"}  # serrure aussi utilisée par le gîte
    done = await _configure(hass, flow, edit)
    saved = done["data"]["properties"][0]
    assert saved["calendar_entities"] == ["calendar.ancien"] and saved["checkin_time"] == "16:00:00"
    assert "location" not in saved and "address" not in saved and saved["create_days_before"] == 3
    assert saved["autolock_delay_min"] == 25  # réglage fait dans une autre étape : conservé
    await hass.async_block_till_done()

    flow = await _menu(hass, entry, "edit_property", property="gite")
    form = {"name": "Gîte", "smartlock_ids": [str(LOCK_ID)], "calendar_entities": ["calendar.test"], "create_days_before": 2,
            "checkin_time": "16:00:00", "checkout_time": "10:00:00", "margin_before_min": 0, "margin_after_min": 0}
    bad = await _configure(hass, flow, form)
    assert bad["errors"] == {"base": "lock_shared"}
    done = await _configure(hass, flow, form)
    gite = done["data"]["properties"][1]
    assert gite["family_members"] == ["person.papa"] and gite["id"] == "gite"
    await hass.async_block_till_done()


async def test_remove_property(hass: HomeAssistant, fake_nuki) -> None:
    entry = make_entry([PROPERTY, home("annexe")])
    await _load(hass, entry)
    flow = await _menu(hass, entry, "remove_property")
    assert flow["step_id"] == "remove_property"
    done = await _configure(hass, flow, {"properties": ["annexe"]})
    assert [p["id"] for p in done["data"]["properties"]] == ["maison"]
    await hass.async_block_till_done()


async def test_steps_abort_without_property_or_profile(hass: HomeAssistant, fake_nuki) -> None:
    entry = make_entry([])
    entry.add_to_hass(hass)
    for step, reason in (("change_type", "no_property"), ("add_profile", "no_property"), ("turnover", "no_property"),
                         ("edit_profile", "no_profile"), ("remove_profile", "no_profile"), ("home_features", "no_primary_home")):
        flow = await _menu(hass, entry, step)
        assert flow["type"] is FlowResultType.ABORT and flow["reason"] == reason, step


# ------------------------------------------------------------------ profils
async def test_add_edit_and_remove_profiles(hass: HomeAssistant, fake_nuki) -> None:
    entry = make_entry([home(profiles=[MENAGE])])
    await _load(hass, entry)

    flow = await _menu(hass, entry, "add_profile")
    bad = await _configure(hass, flow, {**PROFILE_FORM, "property": "maison", "label": ""})
    assert bad["errors"] == {"base": "invalid_profile"}
    done = await _configure(hass, flow, {**PROFILE_FORM, "property": "maison", "label": "Jardinier"})
    assert len(done["data"]["properties"][0]["profiles"]) == 2
    await hass.async_block_till_done()

    flow = await _menu(hass, entry, "edit_profile")
    assert flow["step_id"] == "edit_profile"
    flow = await _configure(hass, flow, {"profile": "maison|dddddddd"})
    assert flow["step_id"] == "edit_profile_form"
    bad = await _configure(hass, flow, {**PROFILE_FORM, "kind": "friends", "keep_code": True})
    assert bad["errors"] == {"base": "calendar_required"}
    done = await _configure(hass, flow, {**PROFILE_FORM, "label": "Ménage du lundi", "enabled": False})
    edited = next(p for p in done["data"]["properties"][0]["profiles"] if p["id"] == "dddddddd")
    assert edited["label"] == "Ménage du lundi" and edited["enabled"] is False
    await hass.async_block_till_done()

    flow = await _menu(hass, entry, "remove_profile")
    assert flow["step_id"] == "remove_profile"
    done = await _configure(hass, flow, {"profiles": ["maison|dddddddd"]})
    assert [p["label"] for p in done["data"]["properties"][0]["profiles"]] == ["Jardinier"]
    await hass.async_block_till_done()


# ------------------------------------------------------------------ ménage entre séjours, réglages
async def test_turnover_requires_a_profile_then_saves(hass: HomeAssistant, fake_nuki, fake_calendars) -> None:
    fake_calendars.events["calendar.test"] = []
    entry = make_entry([{**RENTAL, "profiles": [MENAGE]}])
    await _load(hass, entry)
    flow = await _menu(hass, entry, "turnover", property="maison")
    assert flow["step_id"] == "turnover_form"
    bad = await _configure(hass, flow, {"enabled": True})
    assert bad["errors"] == {"profile_id": "turnover_profile_required"}
    done = await _configure(hass, flow, {"enabled": True, "profile_id": "dddddddd", "latest_end": "20:00:00",
                                         "profile_devices": [str(LOCK_ID)]})
    prop = done["data"]["properties"][0]
    assert prop["turnover"]["enabled"] is True and prop["turnover"]["latest_end"] == "20:00"
    assert prop["profile_devices"] == [str(LOCK_ID)]
    await hass.async_block_till_done()


async def test_settings_reject_a_too_long_prefix(hass: HomeAssistant, fake_nuki) -> None:
    entry = make_entry()
    await _load(hass, entry)
    flow = await _menu(hass, entry, "settings")
    bad = await _configure(hass, flow, {"prefix": "X" * 30})
    assert bad["type"] is FlowResultType.FORM and bad["errors"] == {"prefix": "prefix_too_long"}
    done = await _configure(hass, flow, {"prefix": "NA", "webhook_secret": "  s3cret  "})
    assert done["data"]["prefix"] == "NA" and done["data"]["webhook_secret"] == "s3cret"
    await hass.async_block_till_done()


async def test_cleaner_code_conflicts_with_turnover(hass: HomeAssistant, fake_nuki, fake_calendars) -> None:
    fake_calendars.events["calendar.test"] = []
    entry = make_entry([{**RENTAL, "profiles": [MENAGE], "turnover": {"enabled": True, "profile_id": "dddddddd"}}])
    await _load(hass, entry)
    flow = await _menu(hass, entry, "cleaner_code", property="maison")
    assert flow["step_id"] == "cleaner_code_form"
    bad = await _configure(hass, flow, {"cleaner_enabled": True, "cleaner_after_min": 15, "cleaner_before_min": 30,
                                        "cleaner_default_hours": 2, "cleaner_max_hours": 6, "cleaner_notify": False})
    assert bad["type"] is FlowResultType.FORM and bad["errors"] == {"base": "cleaner_turnover_conflict"}
