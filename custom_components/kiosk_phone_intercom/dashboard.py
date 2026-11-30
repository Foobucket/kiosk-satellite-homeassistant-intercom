"""Provision a shared storage dashboard and a view for each phone."""
import asyncio
from copy import deepcopy
import inspect
from urllib.parse import urlsplit

from homeassistant.components import frontend
from homeassistant.components.lovelace.const import LOVELACE_DATA
from homeassistant.exceptions import HomeAssistantError

from .const import DOMAIN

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
    """Reuse a managed dashboard and append a view without replacing user edits."""
    lock = hass.data.setdefault(DOMAIN, {}).setdefault('dashboard_lock', asyncio.Lock())
    async with lock:
        await ensure_resource(hass)
        collection = dashboards_collection(hass)
        dashboards = hass.data[LOVELACE_DATA].dashboards
        entries = hass.config_entries.async_entries(DOMAIN)
        # Entries are returned in stable creation order. Only reuse a dashboard
        # recorded by this integration, never an unrelated same-named dashboard.
        recorded = [e.data.get('managed_dashboard') for e in entries if e.data.get('managed_dashboard')]
        path = next((name for name in recorded if name in dashboards), None)
        if not path and recorded:
            raise HomeAssistantError('The managed Phone Intercom dashboard is missing; restore it or configure a dashboard manually')
        created = None
        if not path:
            base = 'kiosk-phone-intercom'
            path = base
            used = {item['url_path'] for item in collection.async_items()}
            suffix = 2
            while path in used or frontend.async_panel_exists(hass, path):
                path = f'{base}-{suffix}'
                suffix += 1
            created = await collection.async_create_item({'url_path': path, 'title': 'Phone Intercom',
                'icon': 'mdi:phone-in-talk', 'show_in_sidebar': True, 'require_admin': False})
        dashboard = dashboards[path]
        try:
            if created:
                config = {'views': []}
            else:
                config = deepcopy(await dashboard.async_load(False))
            views = config.setdefault('views', [])
            current_path = entry.data.get('dashboard_path', '')
            if entry.data.get('managed_dashboard') == path and current_path.startswith(f'/{path}/'):
                # Preserve an existing (possibly edited or deliberately deleted) view.
                return
            # A previous save may have succeeded before entry metadata was stored.
            existing = next((view for view in views if any(
                card.get('type') == 'custom:kiosk-phone-intercom-card' and card.get('entry_id') == entry.entry_id
                for card in view.get('cards', []) if isinstance(card, dict))), None)
            if existing and isinstance(existing.get('path'), str) and existing['path']:
                view_path = existing['path']
            else:
                base = 'phone-' + entry.entry_id.lower()
                used_paths = {view.get('path') for view in views}
                view_path = base
                suffix = 2
                while view_path in used_paths:
                    view_path = f'{base}-{suffix}'
                    suffix += 1
                views.append({'title': entry.data['display_name'], 'path': view_path,
                              'visible': [{'user': entry.data['user_id']}],
                              'cards': [{'type': 'custom:kiosk-phone-intercom-card', 'entry_id': entry.entry_id}]})
                await dashboard.async_save(config)
            hass.config_entries.async_update_entry(entry, data={**entry.data, 'managed_dashboard': path,
                                                                 'dashboard_path': f'/{path}/{view_path}'})
        except Exception:
            if created:
                await collection.async_delete_item(created['id'])
            raise
