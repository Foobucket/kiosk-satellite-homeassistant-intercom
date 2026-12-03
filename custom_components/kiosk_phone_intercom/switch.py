"""Persistent incoming-call notification setting for each phone."""
from homeassistant.components.switch import SwitchEntity
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity import EntityCategory

from .notification_settings import STICKY, device_info, save_option


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([PersistentNotificationSwitch(entry), IntercomEncryptionSwitch(entry)])


class PersistentNotificationSwitch(SwitchEntity):
    _attr_has_entity_name = True
    _attr_entity_category = EntityCategory.CONFIG
    _attr_name = 'Keep call notification until call ends'
    _attr_icon = 'mdi:bell-ring-outline'

    def __init__(self, entry):
        self.entry = entry
        self._attr_unique_id = f'{entry.entry_id}_{STICKY}'
        self._attr_device_info = device_info(entry)

    @property
    def is_on(self):
        return self.entry.options.get(STICKY, False)

    async def async_turn_on(self, **kwargs):
        save_option(self.hass, self.entry, STICKY, True)
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs):
        save_option(self.hass, self.entry, STICKY, False)
        self.async_write_ha_state()


class IntercomEncryptionSwitch(SwitchEntity):
    """Reload the phone endpoint when its intercom encryption changes."""

    _attr_has_entity_name = True
    _attr_entity_category = EntityCategory.CONFIG
    _attr_name = 'Encrypt intercom communications'
    _attr_icon = 'mdi:lock-outline'

    def __init__(self, entry):
        self.entry = entry
        self._attr_unique_id = f'{entry.entry_id}_intercom_tls'
        self._attr_device_info = device_info(entry)

    @property
    def is_on(self):
        return self.entry.data.get('tls', False)

    async def _set_encryption(self, enabled):
        if self.is_on == enabled:
            return
        self.hass.config_entries.async_update_entry(
            self.entry, data={**self.entry.data, 'tls': enabled})
        if not await self.hass.config_entries.async_reload(self.entry.entry_id):
            raise HomeAssistantError('Could not reload the phone intercom after changing encryption')

    async def async_turn_on(self, **kwargs):
        await self._set_encryption(True)

    async def async_turn_off(self, **kwargs):
        await self._set_encryption(False)
