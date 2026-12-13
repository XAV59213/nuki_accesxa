"""Problèmes (Repairs) : jeton, Keypad absent, limite de codes, suppression massive, calendrier.

Le problème « calendrier injoignable » est réparable : l'assistant propose de choisir un autre
calendrier Home Assistant ou une autre URL iCal pour le logement concerné.

Les problèmes sont rattachés à l'entrée (``config_entry_id``, HA ≥ 2026.11) quand c'est
possible ; sur une version plus ancienne le paramètre est ignoré. Aucun nom de voyageur,
aucun code dans les textes.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:  # Home Assistant ≥ 2026.9 valide avec probatio (même API) ; « voluptuous » y est un alias
    import probatio as vol
    from homeassistant.components.repairs import RepairsFlowResult
else:
    import voluptuous as vol
from homeassistant.components.repairs import RepairsFlow
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import issue_registry as ir, selector

from .const import CONF_CALENDAR_ENTITIES, CONF_ICAL_URLS, CONF_PROPERTIES, DOMAIN
from .hygiene import apply_calendar_fix


@callback
def async_raise_issue(
    hass: HomeAssistant, entry: ConfigEntry, issue_id: str, translation_key: str,
    placeholders: dict[str, str] | None = None, *, severity: ir.IssueSeverity = ir.IssueSeverity.WARNING,
    fix_data: dict[str, str] | None = None,
) -> None:
    """Crée (ou met à jour) un problème ; réparable par un assistant seulement si ``fix_data`` est fourni."""
    kwargs: dict[str, Any] = {
        "is_fixable": fix_data is not None, "severity": severity, "translation_key": translation_key,
        "translation_placeholders": placeholders or {},
    }
    if fix_data is not None:
        kwargs["data"] = fix_data
    full_id = f"{entry.entry_id}_{issue_id}"
    try:
        link: dict[str, Any] = {"config_entry_id": entry.entry_id}  # paramètre ajouté par HA 2026.11
        ir.async_create_issue(hass, DOMAIN, full_id, **link, **kwargs)
    except TypeError:  # HA < 2026.11 : pas de config_entry_id
        ir.async_create_issue(hass, DOMAIN, full_id, **kwargs)


@callback
def async_clear_issue(hass: HomeAssistant, entry: ConfigEntry, issue_id: str) -> None:
    ir.async_delete_issue(hass, DOMAIN, f"{entry.entry_id}_{issue_id}")


class CalendarFixFlow(RepairsFlow):
    """Assistant de réparation : choisir un autre calendrier pour un logement dont la source est injoignable."""

    def __init__(self, entry_id: str, property_id: str) -> None:
        self._entry_id = entry_id
        self._property_id = property_id

    async def async_step_init(self, user_input: dict[str, str] | None = None) -> RepairsFlowResult:
        return await self.async_step_confirm()

    async def async_step_confirm(self, user_input: dict[str, Any] | None = None) -> RepairsFlowResult:
        entry = self.hass.config_entries.async_get_entry(self._entry_id)
        if entry is None:
            return self.async_abort(reason="entry_not_found")
        props = list(entry.options.get(CONF_PROPERTIES, entry.data.get(CONF_PROPERTIES, [])))
        current = next((p for p in props if p.get("id") == self._property_id), None)
        if current is None:
            return self.async_abort(reason="property_not_found")
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                props = apply_calendar_fix(
                    props, self._property_id,
                    list(user_input.get(CONF_CALENDAR_ENTITIES, [])), list(user_input.get(CONF_ICAL_URLS, [])))
            except ValueError:
                errors["base"] = "no_source"
            else:
                self.hass.config_entries.async_update_entry(entry, options={**entry.options, CONF_PROPERTIES: props})
                self.hass.config_entries.async_schedule_reload(entry.entry_id)
                return self.async_create_entry(data={})
        schema = vol.Schema({
            vol.Optional(CONF_CALENDAR_ENTITIES, default=current.get(CONF_CALENDAR_ENTITIES, [])): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="calendar", multiple=True)),
            vol.Optional(CONF_ICAL_URLS, default=current.get(CONF_ICAL_URLS, [])): selector.TextSelector(
                selector.TextSelectorConfig(multiple=True, type=selector.TextSelectorType.URL)),
        })
        return self.async_show_form(
            step_id="confirm", data_schema=schema, errors=errors,
            description_placeholders={"property": str(current.get("name", self._property_id))})


async def async_create_fix_flow(
    hass: HomeAssistant, issue_id: str, data: dict[str, str | int | float | None] | None,
) -> RepairsFlow:
    """Crée l'assistant de réparation (seul le problème de calendrier est réparable)."""
    if data and data.get("property_id") and data.get("entry_id"):
        return CalendarFixFlow(str(data["entry_id"]), str(data["property_id"]))
    raise ValueError(f"issue {issue_id} is not fixable")
