"""Multiple configuration flow validation."""
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from custom_components.kiosk_phone_intercom.config_flow import ConfigFlow


async def test_multiple_entries_choose_unique_port_and_reject_conflicts():
    flow = ConfigFlow()
    flow.hass = SimpleNamespace(auth=SimpleNamespace(async_get_users=AsyncMock(return_value=[
        SimpleNamespace(id='user', name='User', is_active=True, system_generated=False)
    ])))
    flow._async_current_entries = Mock(return_value=[
        SimpleNamespace(data={'local_ip': '192.168.1.2', 'port': 8767})
    ])
    flow.async_show_form = Mock(side_effect=lambda **kwargs: kwargs)
    flow.async_create_entry = Mock(side_effect=lambda **kwargs: kwargs)
    form = await flow.async_step_user()
    assert form['data_schema']({'user_id': 'user', 'local_ip': '192.168.1.2',
                                'key': 'key', 'notify_service': 'mobile_app_phone',
                                'display_name': 'Second'})['port'] == 8768
    data = {'user_id': 'user', 'local_ip': '192.168.1.2', 'key': 'key',
            'notify_service': 'mobile_app_phone', 'port': 8767, 'display_name': 'Second'}
    conflict = await flow.async_step_user(data)
    assert conflict['errors']['port'] == 'port_in_use'
    data['port'] = 8768
    created = await flow.async_step_user(data)
    assert created['title'] == 'Second'
    assert created['data'] == data
