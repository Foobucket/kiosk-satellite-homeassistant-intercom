"""Configure one shared-key phone endpoint."""
import ipaddress
import re
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers import selector
from .const import DOMAIN


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        entries = self._async_current_entries()
        used_ports = {entry.data.get('port') for entry in entries}
        default_port = next((port for port in range(8767, 65536) if port not in used_ports), 8767)
        errors = {}
        users = [user for user in await self.hass.auth.async_get_users()
                 if user.is_active and not user.system_generated]
        if user_input is not None:
            try:
                ipaddress.IPv4Address(user_input['local_ip'])
                if not re.fullmatch(r'mobile_app_[a-z0-9_]+', user_input['notify_service']):
                    errors['notify_service'] = 'invalid_notify'
                if not user_input['key'].strip():
                    errors['key'] = 'invalid_key'
                if user_input.get('user_id') not in {user.id for user in users}:
                    errors['user_id'] = 'invalid_user'
                if any(entry.data.get('local_ip') == user_input['local_ip'] and
                       entry.data.get('port') == user_input['port'] for entry in entries):
                    errors['port'] = 'port_in_use'
            except ValueError:
                errors['base'] = 'invalid_ip'
            if not errors:
                return self.async_create_entry(title=user_input['display_name'], data=user_input)
        return self.async_show_form(step_id='user', errors=errors, data_schema=vol.Schema({
            vol.Required('user_id'): selector.SelectSelector(selector.SelectSelectorConfig(
                options=[{'value': user.id, 'label': f'{user.name} ({user.id[:8]})'} for user in users],
                mode=selector.SelectSelectorMode.DROPDOWN)),
            vol.Required('local_ip'): str,
            vol.Required('key'): selector.TextSelector(selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)),
            vol.Required('notify_service'): str,
            vol.Required('port', default=default_port): vol.All(vol.Coerce(int), vol.Range(min=1024, max=65535)),
            vol.Required('display_name', default='My phone'): vol.All(str, vol.Length(min=1, max=50)),
        }))
