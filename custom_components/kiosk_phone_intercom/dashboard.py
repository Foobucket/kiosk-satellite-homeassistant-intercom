"""Provision a separate storage dashboard without modifying existing dashboards."""
import inspect
from urllib.parse import urlsplit

from homeassistant.components import frontend
from homeassistant.components.lovelace.const import LOVELACE_DATA
from homeassistant.exceptions import HomeAssistantError

RESOURCE = '/kiosk_phone_intercom/card.js'


async def ensure_resource(hass):
    resources = hass.data[LOVELACE_DATA].resources
    # async_get_info initializes the storage collection before inspecting it.
    await resources.async_get_info()
    for item in resources.async_items():
        if urlsplit(item.get('url', '')).path == RESOURCE:
            if item.get('type') != 'module':
                raise HomeAssistantError('Existing intercom resource is not a JavaScript module')
            return
    if not hasattr(resources, 'async_create_item'):
        raise HomeAssistantError('Lovelace resources use YAML; add the card resource manually')
    await resources.async_create_item({'res_type': 'module', 'url': RESOURCE})


def dashboards_collection(hass):
    """Locate Core's live storage collection via its registered dashboard command.

    Core does not expose the collection on LovelaceData. This uses the registered
    handler's bound collection, so failures are reported rather than editing the
    underlying storage file or replacing a user dashboard.
    """
    handler, _schema = hass.data['websocket_api']['lovelace/dashboards/create']
    bound = inspect.unwrap(handler)
    owner = getattr(bound, '__self__', None)
    collection = getattr(owner, 'storage_collection', None)
    if collection is None:
        raise HomeAssistantError('Cannot access the live Lovelace dashboard collection')
    return collection


async def ensure_dashboard(hass, entry):
    await ensure_resource(hass)
    if entry.data.get('managed_dashboard'):
        # The user may have edited or deleted it: do not overwrite or recreate it.
        return
    collection = dashboards_collection(hass)
    base = 'kiosk-phone-intercom'
    path = base
    used = {item['url_path'] for item in collection.async_items()}
    suffix = 2
    while path in used or frontend.async_panel_exists(hass, path):
        path = f'{base}-{suffix}'
        suffix += 1
    item = await collection.async_create_item({'url_path': path, 'title': f"Phone Intercom - {entry.data['display_name']}",
                                                'icon': 'mdi:phone-in-talk', 'show_in_sidebar': True,
                                                'require_admin': False})
    try:
        dash = hass.data[LOVELACE_DATA].dashboards[path]
        await dash.async_save({'views': [{'title': 'Intercom', 'path': 'call',
                                          'cards': [{'type': 'custom:kiosk-phone-intercom-card', 'entry_id': entry.entry_id}]}]})
    except Exception:
        await collection.async_delete_item(item['id'])
        raise
    data = {**entry.data, 'managed_dashboard': path, 'dashboard_path': f'/{path}/call'}
    hass.config_entries.async_update_entry(entry, data=data)
