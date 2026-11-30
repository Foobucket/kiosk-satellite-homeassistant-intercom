"""Verify concurrent phone audio keeps order and respects PTT segments."""
import asyncio
import base64
from types import SimpleNamespace

from custom_components.kiosk_phone_intercom.bridge import AudioBudget, Bridge, Call


class SlowSocket:
    def __init__(self):
        self.frames = []
        self.entered = asyncio.Event()
        self.release = asyncio.Event()

    async def send_bytes(self, pcm):
        if not self.entered.is_set():
            self.entered.set()
            await self.release.wait()
        self.frames.append(pcm)

    async def send_json(self, obj):
        pass


async def test_concurrent_audio_is_sent_in_order():
    bridge = Bridge('secret', '127.0.0.1', 1234, 'phone', 'Phone', lambda *_: None, lambda *_: None)
    owner, socket = object(), SlowSocket()
    call = Call('id', 'kiosk', '127.0.0.1', 1234, 'Kiosk', '', state='in_call', owner=owner, socket=socket)
    call.outgoing_budget = AudioBudget();bridge.call = call
    await bridge.set_talk(owner, True, 11)
    tasks = [asyncio.create_task(bridge.send_pcm(owner, base64.b64encode(bytes([n, 0])).decode(), 11)) for n in range(6)]
    await socket.entered.wait();await asyncio.sleep(0)
    socket.release.set();await asyncio.gather(*tasks)
    assert socket.frames == [bytes([n, 0]) for n in range(6)]


async def test_release_and_next_segment_drop_old_waiting_audio():
    bridge = Bridge('secret', '127.0.0.1', 1234, 'phone', 'Phone', lambda *_: None, lambda *_: None)
    owner, socket = object(), SlowSocket()
    call = Call('id', 'kiosk', '127.0.0.1', 1234, 'Kiosk', '', state='in_call', owner=owner, socket=socket)
    call.outgoing_budget = AudioBudget();bridge.call = call
    await bridge.set_talk(owner, True, 1)
    first = asyncio.create_task(bridge.send_pcm(owner, 'AQA=', 1))
    await socket.entered.wait()
    delayed = asyncio.create_task(bridge.send_pcm(owner, 'AgA=', 1))
    await asyncio.sleep(0)
    release = asyncio.create_task(bridge.set_talk(owner, False, 2))
    await asyncio.sleep(0)
    socket.release.set()
    await asyncio.gather(first, delayed, release)
    await bridge.set_talk(owner, True, 3)
    await bridge.send_pcm(owner, 'AwA=', 1)
    await bridge.send_pcm(owner, 'BAA=', 3)
    assert socket.frames == [b'\x01\x00', b'\x04\x00']


async def test_server_limits_outstanding_audio():
    import pytest
    bridge = Bridge('secret', '127.0.0.1', 1234, 'phone', 'Phone', lambda *_: None, lambda *_: None)
    owner, socket = object(), SlowSocket()
    call = Call('id', 'kiosk', '127.0.0.1', 1234, 'Kiosk', '', state='in_call', owner=owner, socket=socket)
    call.outgoing_budget = AudioBudget();bridge.call = call
    await bridge.set_talk(owner, True, 1)
    tasks = [asyncio.create_task(bridge.send_pcm(owner, 'AQA=', 1)) for _ in range(12)]
    await socket.entered.wait();await asyncio.sleep(0)
    assert call.send_waiters == 12
    with pytest.raises(ValueError, match='queue is full'):
        await bridge.send_pcm(owner, 'AQA=', 1)
    socket.release.set();await asyncio.gather(*tasks)
    assert call.send_waiters == 0 and len(socket.frames) == 12
