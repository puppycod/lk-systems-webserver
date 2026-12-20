"""Select the operating mode requested through the LK Webserver."""
from homeassistant.components.select import SelectEntity
from homeassistant.const import EntityCategory
from homeassistant.exceptions import ServiceValidationError

from . import DOMAIN
from .coordinator import HOLIDAY_END, SYSTEM_MODES
from .entity import LKHubEntity, LKRoomEntity, discover_rooms

MODE_VALUES = {option: int(value) for value, option in SYSTEM_MODES.items()}


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([LKRequestedSystemMode(entry)])
    discover_rooms(entry, async_add_entities, lambda tid: [
        LKRoomSensorMode(entry.runtime_data, entry.unique_id, tid)
    ])


class LKRequestedSystemMode(LKHubEntity, SelectEntity):
    _attr_options = list(MODE_VALUES)

    def __init__(self, entry):
        super().__init__(entry.runtime_data, entry.unique_id, "requested_system_mode")
        self.entry = entry

    @property
    def available(self):
        return super().available and self.current_option is not None

    @property
    def current_option(self):
        return SYSTEM_MODES.get(self.coordinator.system.get("override_web"))

    async def async_select_option(self, option):
        args = {"value": MODE_VALUES[option]}
        if option == "holiday":
            end = self.entry.options.get(HOLIDAY_END)
            if not end:
                raise ServiceValidationError(
                    translation_domain=DOMAIN, translation_key="holiday_end_required"
                )
            args["end"] = end
        await self.coordinator.run("system_mode", args)


class LKRoomSensorMode(LKRoomEntity, SelectEntity):
    """Select the thermostat's configured temperature sensor mode."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_options = ["room", "floor", "room_floor_min", "room_floor_max"]
    _values = {"0": "room", "1": "floor", "2": "room_floor_min", "3": "room_floor_max"}
    _codes = {value: int(code) for code, value in _values.items()}

    def __init__(self, coordinator, mac, tid):
        super().__init__(coordinator, mac, tid, "sensor_mode")
        self._attr_translation_key = "sensor_mode"

    @property
    def current_option(self):
        return self._values.get(str(self.coordinator.details.get(self.tid, {}).get("sensor_mode")))

    async def async_select_option(self, option):
        await self.coordinator.run("setting", {
            "tid": self.tid, "key": "sensor_mode", "value": self._codes[option],
        })
