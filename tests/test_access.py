from types import SimpleNamespace
from unittest.mock import AsyncMock
import pytest
from custom_components.kiosk_phone_intercom import ws_subscribe, ws_action, ws_audio, ws_talk, ws_call

class Connection:
    def __init__(self, user):
        self.user = SimpleNamespace(id=user); self.subscriptions = {}; self.events = []; self.results = []; self.errors = []
    def send_result(self, id, result=None): self.results.append((id, result))
    def send_event(self, id, event): self.events.append((id, event))
    def send_error(self, id, code, message): self.errors.append((id, code, message))

class Bridge:
    def __init__(self):
        self.call = None; self.answer = AsyncMock(); self.end = AsyncMock(); self.send_pcm = AsyncMock(); self.set_talk = AsyncMock(); self.place_call = AsyncMock()
    def snapshot(self): return {'state':'idle', 'caller':'', 'call_id':''}

@pytest.fixture
def env():
    bridge = Bridge()
    active = {'entry':SimpleNamespace(data={'user_id':'allowed'}), 'bridge':bridge, 'subscribers':{}}
    hass = SimpleNamespace(data={'kiosk_phone_intercom':{'active':active}})
    return hass, bridge, active

async def test_unauthorized_cannot_subscribe_or_control(env):
    hass, bridge, active = env
    conn = Connection('other')
    ws_subscribe(hass, conn, {'id':1})
    await ws_action.__wrapped__(hass, conn, {'id':2,'action':'answer'})
    await ws_audio.__wrapped__(hass, conn, {'id':3,'pcm':'AAA='})
    await ws_talk.__wrapped__(hass, conn, {'id':4,'on':True})
    await ws_call.__wrapped__(hass, conn, {'id':5,'kiosk_id':'kitchen'})
    assert [e[1] for e in conn.errors] == ['unauthorized'] * 5
    assert not active['subscribers']; bridge.answer.assert_not_awaited(); bridge.send_pcm.assert_not_awaited()

async def test_authorized_user_must_subscribe_and_can_answer(env):
    hass, bridge, active = env
    conn = Connection('allowed')
    await ws_action.__wrapped__(hass, conn, {'id':1,'action':'answer'})
    assert conn.errors[-1][1] == 'not_subscribed'
    ws_subscribe(hass, conn, {'id':2})
    assert conn.events[-1][1]['state'] == 'idle'
    await ws_action.__wrapped__(hass, conn, {'id':3,'action':'answer'})
    bridge.answer.assert_awaited_once_with(conn)
    await ws_audio.__wrapped__(hass, conn, {'id':4,'pcm':'AAA='})
    bridge.send_pcm.assert_awaited_once_with(conn, 'AAA=', 0)
    await ws_talk.__wrapped__(hass, conn, {'id':5,'on':True})
    bridge.set_talk.assert_awaited_once_with(conn, True, 0)
    await ws_call.__wrapped__(hass, conn, {'id':6,'kiosk_id':'kitchen'})
    bridge.place_call.assert_awaited_once_with(conn, 'kitchen')
    conn.subscriptions[2]()
    assert not active['subscribers']
