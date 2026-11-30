"""Companion entity resolution preserves actionable notifications."""
from types import SimpleNamespace
from unittest.mock import patch
from custom_components.kiosk_phone_intercom.notifications import mobile_notify_target


def environment():
    entity = SimpleNamespace(id='registry-id', domain='notify', platform='mobile_app', disabled_by=None, config_entry_id='phone')
    app = SimpleNamespace(domain='mobile_app', data={'webhook_id': 'secret-target'})
    service = SimpleNamespace(registered_targets={'mobile_app_phone': 'secret-target', 'mobile_app_other': 'other'})
    hass = SimpleNamespace(config_entries=SimpleNamespace(async_get_entry=lambda key: app),
                           data={'mobile_app': {'notify': service}},
                           services=SimpleNamespace(has_service=lambda domain, action: True))
    return hass, entity, service


def test_resolves_selected_entity_and_tracks_action_rename():
    hass, entity, service = environment()
    registry = SimpleNamespace(async_get=lambda identifier: entity)
    with patch('custom_components.kiosk_phone_intercom.notifications.er.async_get', return_value=registry):
        assert mobile_notify_target(hass, 'notify.phone') == ('registry-id', 'mobile_app_phone')
        service.registered_targets = {'mobile_app_renamed': 'secret-target'}
        assert mobile_notify_target(hass, 'registry-id') == ('registry-id', 'mobile_app_renamed')
        service.registered_targets = {'mobile_app_other': 'other'}
        assert mobile_notify_target(hass, 'registry-id') is None
        entity.platform = 'other'
        assert mobile_notify_target(hass, 'registry-id') is None
