"""Virtual kiosk management authorization, redirects, and safe switcher URLs."""
from types import SimpleNamespace
import pytest
from custom_components.kiosk_phone_intercom import ws_management, management_target, MANAGEMENT_PATH
from custom_components.kiosk_phone_intercom.discovery import Peer, safe_admin_origin, safe_dns_name
from tests.test_access import Connection


@pytest.mark.parametrize(('value','expected'), [
    ('http://192.168.1.20:2324','http://192.168.1.20:2324'),
    ('https://Kitchen.local:444/','https://kitchen.local:444'),
    ('https://example.local/path',''), ('https://example.local/?q=x',''),
    ('https://example.local/#a',''), ('https://user:pass@example.local',''),
    ('javascript:alert(1)',''), ('https://example.local:99999',''),
    ('https://good.local\\@evil.local',''), ('https://good.local\n.evil.local',''),
])
def test_admin_url_must_be_safe_origin(value,expected):
    assert safe_admin_origin(value) == expected


def test_peer_prefers_admin_origin_then_tls_dns_then_address():
    p=Peer('instance','id','Kitchen','192.168.1.20',2324,True,
           admin_origin='https://kitchen.example',dns_name='kitchen.local')
    assert p.management_origin() == 'https://kitchen.example'
    p.admin_origin='';assert p.management_origin() == 'https://kitchen.local:2324'
    p.dns_name='';assert p.management_origin() == 'https://192.168.1.20:2324'
    p.admin_tls=False;assert p.management_origin() == 'http://192.168.1.20:2324'
    assert safe_dns_name('A-Device.local') == 'a-device.local'
    assert not safe_dns_name('example.local/evil')


def test_management_authorizes_only_selected_user_or_admin():
    discovery=SimpleNamespace(management_snapshot=lambda:[{'name':'Kitchen','origin':'http://192.168.1.2:2324'}])
    bridge=SimpleNamespace(display_name='Nate phone', snapshot=lambda:{'state':'idle'})
    entry=SimpleNamespace(data={'user_id':'selected','dashboard_path':'/lovelace/intercom'})
    hass=SimpleNamespace(data={'kiosk_phone_intercom':{'entries':{'first':{'entry':entry,'bridge':bridge,'discovery':discovery}}}})
    other=Connection('other');other.user.is_admin=False
    ws_management(hass,other,{'id':1});assert other.errors[0][1]=='unauthorized'
    selected=Connection('selected');selected.user.is_admin=False
    ws_management(hass,selected,{'id':2});assert selected.results[0][1]['kiosks'][0]['name']=='Kitchen'
    admin=Connection('admin');admin.user.is_admin=True
    ws_management(hass,admin,{'id':3});assert admin.results[0][1]['name']=='Nate phone'


def test_redirect_target_uses_local_ha_config_not_request_host():
    hass=SimpleNamespace(data={'kiosk_phone_intercom':{'management_panel_available':True}},
        config=SimpleNamespace(internal_url='https://home.local:8443',api=SimpleNamespace(use_ssl=False,port=8123)))
    entry=SimpleNamespace(entry_id='first', data={'local_ip':'192.168.1.5'})
    assert management_target(hass,entry,'192.168.1.5')==f'https://home.local:8443/{MANAGEMENT_PATH}?entry_id=first'
    hass.config.internal_url=None
    assert management_target(hass,entry,'192.168.1.5')==f'http://192.168.1.5:8123/{MANAGEMENT_PATH}?entry_id=first'
    hass.data['kiosk_phone_intercom']['management_panel_available']=False
    assert management_target(hass,entry,'192.168.1.5') is None


def test_management_targets_selected_phone_and_admin_can_view_it():
    def active(user, name):
        return {'entry': SimpleNamespace(data={'user_id': user}),
                'bridge': SimpleNamespace(display_name=name, snapshot=lambda: {'state': 'idle'}),
                'discovery': SimpleNamespace(management_snapshot=lambda: [])}
    hass = SimpleNamespace(data={'kiosk_phone_intercom': {'entries': {
        'first': active('a', 'First'), 'second': active('b', 'Second')}}})
    admin = Connection('admin'); admin.user.is_admin = True
    ws_management(hass, admin, {'id': 1, 'entry_id': 'second'})
    assert admin.results[-1][1]['name'] == 'Second'
    user = Connection('a'); user.user.is_admin = False
    ws_management(hass, user, {'id': 2, 'entry_id': 'second'})
    assert user.errors[-1][1] == 'unauthorized'
