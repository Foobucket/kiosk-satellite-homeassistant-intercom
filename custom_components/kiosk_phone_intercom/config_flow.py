"""Configure one shared-key phone endpoint."""
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers import selector
from homeassistant.exceptions import HomeAssistantError
from .const import DOMAIN
from .network import async_available_networks
from .notifications import mobile_notify_target


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        entries = self._async_current_entries()
        used_ports = {entry.data.get('port') for entry in entries}
        default_port = next((port for port in range(8767, 65536) if port not in used_ports), 8767)
        errors = {}
        try:
            networks = await async_available_networks(self.hass)
        except HomeAssistantError:
            networks = {}
        if not networks:
            errors['base'] = 'network_unavailable'
        users = [user for user in await self.hass.auth.async_get_users()
                 if user.is_active and not user.system_generated]
        if user_input is not None:
            notify_target = mobile_notify_target(self.hass, user_input['notify_entity'])
            if not notify_target:
                errors['notify_entity'] = 'invalid_notify'
            if not user_input['key'].strip():
                errors['key'] = 'invalid_key'
            if user_input.get('user_id') not in {user.id for user in users}:
                errors['user_id'] = 'invalid_user'
            selected = user_input.get('network')
            if selected is not None and selected not in networks:
                errors['base'] = 'invalid_network'
            elif len(networks) > 1 and not selected:
                errors['base'] = 'invalid_network'
            if user_input['port'] in used_ports:
                errors['port'] = 'port_in_use'
            if not errors:
                return self.async_create_entry(title=user_input['display_name'],
                                               data={**user_input, 'notify_entity': notify_target[0],
                                                     'network': selected or next(iter(networks))})
        fields = {
            vol.Required('user_id'): selector.SelectSelector(selector.SelectSelectorConfig(
                options=[{'value': user.id, 'label': f'{user.name} ({user.id[:8]})'} for user in users],
                mode=selector.SelectSelectorMode.DROPDOWN)),
            vol.Required('key'): selector.TextSelector(selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)),
            vol.Required('notify_entity'): selector.EntitySelector(selector.EntitySelectorConfig(
                filter={'domain': 'notify', 'integration': 'mobile_app'})),
            vol.Required('port', default=default_port): vol.All(vol.Coerce(int), vol.Range(min=1024, max=65535)),
            vol.Required('display_name', default='My phone'): vol.All(str, vol.Length(min=1, max=50)),
        }
        if len(networks) > 1:
            fields[vol.Required('network')] = self._network_selector(networks)
        return self.async_show_form(step_id='user', errors=errors, data_schema=vol.Schema(fields))

    @staticmethod
    def _network_selector(networks):
        return selector.SelectSelector(selector.SelectSelectorConfig(
            options=[{'value': key, 'label': value['label']} for key, value in networks.items()],
            mode=selector.SelectSelectorMode.DROPDOWN))

    async def async_step_reconfigure(self, user_input=None):
        entry = self._get_reconfigure_entry()
        try:
            networks = await async_available_networks(self.hass)
        except HomeAssistantError:
            networks = {}
        errors = {}
        if not networks:
            errors['base'] = 'network_unavailable'
        elif user_input is not None:
            if user_input.get('network') not in networks:
                errors['base'] = 'invalid_network'
            else:
                return self.async_update_reload_and_abort(entry, data_updates={'network': user_input['network']})
        field = vol.Required('network', default=entry.data['network']) if entry.data.get('network') in networks else vol.Required('network')
        return self.async_show_form(step_id='reconfigure', errors=errors,
                                    data_schema=vol.Schema({field: self._network_selector(networks)}))
