from custom_components.kiosk_phone_intercom.auth import TokenVerifier, fingerprint, issue
from zeroconf import DNSIncoming
from custom_components.kiosk_phone_intercom.mdns import announcement


def test_upstream_token_and_independent_openssl_vector():
    token = ('eyJpbnRlcmNvbSI6ImNhbGwtMSIsImZyb20iOiJraW9zay0xIiwibiI6IjciLCJleHAiOjE3MDAwMDAwNjAwMDB9'
             '.VTih9m9FcwtaKVsJ9e3lVOg19dlHdWA2KVQSt_Uzyeo=')
    assert issue('correct horse','call-1','kiosk-1','7',1700000000000) == token
    v = TokenVerifier('correct horse')
    assert v.verify(token,'call-1','kiosk-1',1700000000000)
    assert not v.verify(token,'call-1','kiosk-1',1700000000000)
    assert not TokenVerifier('wrong').verify(token,'call-1','kiosk-1',1700000000000)
    assert not TokenVerifier('correct horse').verify(token,'call-1','kiosk-1',1700000060000)
    assert fingerprint('abc') == 'ba7816bf'


def test_mdns_decodes_as_five_complete_records():
    data = DNSIncoming(announcement('phone-test','My phone','192.0.2.1',8767))
    assert data.valid and len(data.answers()) == 5
    assert {r.type for r in data.answers()} == {1,12,16,33}
