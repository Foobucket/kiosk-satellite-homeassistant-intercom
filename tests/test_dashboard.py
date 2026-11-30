"""Shared dashboard provisioning and migration."""
import asyncio
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from custom_components.kiosk_phone_intercom.dashboard import ensure_dashboard
from homeassistant.components.lovelace.const import LOVELACE_DATA


class Dashboard:
    def __init__(self, config=None):
        self.config = config or {'views': []}
    async def async_load(self, force): return deepcopy(self.config)
    async def async_save(self, config): self.config = deepcopy(config)


class Collection:
    def __init__(self, dashboards):
        self.dashboards = dashboards
        self.items = []
    def async_items(self): return self.items
    async def async_create_item(self, data):
        item = {'id': data['url_path'], **data}
        self.items.append(item)
        self.dashboards[item['url_path']] = Dashboard()
        return item
    async def async_delete_item(self, item_id):
        self.items = [item for item in self.items if item['id'] != item_id]
        self.dashboards.pop(item_id)


def make_env():
    dashboards = {}
    collection = Collection(dashboards)
    entries = []
    def update(entry, data): entry.data = data
    hass = SimpleNamespace(data={LOVELACE_DATA: SimpleNamespace(dashboards=dashboards)},
                           config_entries=SimpleNamespace(async_entries=lambda domain: entries, async_update_entry=update))
    return hass, collection, dashboards, entries


def entry(entry_id, user, name, **data):
    return SimpleNamespace(entry_id=entry_id, data={'user_id': user, 'display_name': name, **data})


async def test_shared_dashboard_concurrent_creation_preserves_edits():
    hass, collection, dashboards, entries = make_env()
    first = entry('ABC', 'user-a', 'Alice'); second = entry('DEF', 'user-b', 'Bob')
    entries.extend([first, second])
    with patch('custom_components.kiosk_phone_intercom.dashboard.ensure_resource', new_callable=AsyncMock), \
         patch('custom_components.kiosk_phone_intercom.dashboard.dashboards_collection', return_value=collection), \
         patch('custom_components.kiosk_phone_intercom.dashboard.frontend.async_panel_exists', return_value=False):
        await asyncio.gather(ensure_dashboard(hass, first), ensure_dashboard(hass, second))
        assert len(collection.items) == 1
        assert first.data['managed_dashboard'] == second.data['managed_dashboard']
        dashboard = dashboards[first.data['managed_dashboard']]
        views = dashboard.config['views']
        assert [view['visible'] for view in views] == [[{'user': 'user-a'}], [{'user': 'user-b'}]]
        assert views[0]['cards'][0]['entry_id'] == 'ABC' and views[1]['cards'][0]['entry_id'] == 'DEF'
        assert first.data['dashboard_path'] != second.data['dashboard_path']
        views[0]['title'] = 'Edited'
        await ensure_dashboard(hass, first)
        assert dashboard.config['views'][0]['title'] == 'Edited'
        assert len(dashboard.config['views']) == 2


async def test_migrates_separate_dashboards_without_deleting_or_modifying_original():
    hass, collection, dashboards, entries = make_env()
    dashboards['first'] = Dashboard({'views': [{'title': 'Original', 'path': 'call', 'cards': []}]})
    dashboards['second'] = Dashboard({'views': [{'title': 'My edits', 'path': 'call', 'cards': []}]})
    first = entry('one', 'a', 'First', managed_dashboard='first', dashboard_path='/first/call')
    second = entry('two', 'b', 'Second', managed_dashboard='second', dashboard_path='/second/call')
    entries.extend([first, second])
    with patch('custom_components.kiosk_phone_intercom.dashboard.ensure_resource', new_callable=AsyncMock), \
         patch('custom_components.kiosk_phone_intercom.dashboard.dashboards_collection', return_value=collection):
        await ensure_dashboard(hass, second)
    assert second.data['managed_dashboard'] == 'first'
    assert dashboards['second'].config['views'][0]['title'] == 'My edits'
    assert dashboards['first'].config['views'][0]['title'] == 'Original'
    assert dashboards['first'].config['views'][1]['visible'] == [{'user': 'b'}]
