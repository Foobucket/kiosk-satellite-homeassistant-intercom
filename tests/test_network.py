"""Home Assistant network address selection."""
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.exceptions import ConfigEntryNotReady, HomeAssistantError
from homeassistant.components.network import MDNS_TARGET_IP
from custom_components.kiosk_phone_intercom import async_get_local_address


async def test_selects_ha_multicast_address():
    hass = object()
    with patch('custom_components.kiosk_phone_intercom.async_get_source_ip', new_callable=AsyncMock, return_value='192.168.3.40') as source:
        assert await async_get_local_address(hass) == '192.168.3.40'
        source.assert_awaited_once_with(hass, target_ip=MDNS_TARGET_IP)


@pytest.mark.parametrize('value', ['127.0.0.1', '0.0.0.0', '8.8.8.8', '::1', None])
async def test_unusable_addresses_retry(value):
    with patch('custom_components.kiosk_phone_intercom.async_get_source_ip', new_callable=AsyncMock, return_value=value):
        with pytest.raises(ConfigEntryNotReady):
            await async_get_local_address(object())


async def test_network_failure_retries():
    with patch('custom_components.kiosk_phone_intercom.async_get_source_ip', new_callable=AsyncMock, side_effect=HomeAssistantError('network unavailable')):
        with pytest.raises(ConfigEntryNotReady):
            await async_get_local_address(object())


async def test_enabled_networks_are_identified_by_adapter_and_subnet():
    from custom_components.kiosk_phone_intercom.network import async_available_networks
    adapters = [
        {'name': 'LAN', 'enabled': True, 'ipv4': [
            {'address': '192.168.1.10', 'network_prefix': 24},
            {'address': '10.0.1.2', 'network_prefix': 24},
            {'address': '127.0.0.1', 'network_prefix': 8}]},
        {'name': 'Disabled', 'enabled': False, 'ipv4': [{'address': '192.168.2.10', 'network_prefix': 24}]},
    ]
    with patch('custom_components.kiosk_phone_intercom.network.async_get_adapters', new_callable=AsyncMock, return_value=adapters):
        networks = await async_available_networks(object())
        assert len(networks) == 2
        selected = next(key for key, value in networks.items() if value['address'] == '192.168.1.10')
        adapters[0]['ipv4'][0]['address'] = '192.168.1.25'
        changed = await async_available_networks(object())
        assert changed[selected]['address'] == '192.168.1.25'
        with patch('custom_components.kiosk_phone_intercom.async_available_networks', new_callable=AsyncMock, return_value=changed):
            assert await async_get_local_address(object(), selected) == '192.168.1.25'
            with pytest.raises(ConfigEntryNotReady):
                await async_get_local_address(object(), 'removed-network')
