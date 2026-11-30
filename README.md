# Kiosk Satellite HomeAssistant Intercom 0.6.0 — experimental prototype

An audio-only Home Assistant integration that advertises a virtual kiosk for Kiosk Satellite devices to call and discovers kiosks so the phone can call them. An Android Companion dashboard card lists kiosks and offers answer, call, hold to talk, hands-free, and hangup. No extra mobile app is needed.

**Status:** Tested with Home Assistant Core 2026.11.3, simulated browser audio, and local mock kiosks. Actual kiosk discovery, Android microphone/audio, notification delivery, and NGINX/mobile-network operation still require testing on your devices. This is experimental software. Home Assistant 2026.11.0 or newer is required; only 2026.11.3 was tested.

## Updating from 0.1.x through 0.5.1

1. Cancel any active call. Back up Home Assistant.
2. Replace `/config/custom_components/kiosk_phone_intercom` with the folder of the same name from the 0.6.0 ZIP and restart Home Assistant.
3. Your saved shared key, Home Assistant user, notification service, port and virtual name are retained. Home Assistant selects the LAN address automatically for existing entries. The previously saved HA address, kiosk IP and kiosk ID may remain in storage but are ignored. To choose a particular enabled network, use the integration entry’s **Reconfigure** action. You do **not** need to remove and re-add the integration.
4. For a 0.1.x entry without a managed dashboard, the integration attempts to register the card resource and create a separate **Phone Intercom** dashboard. A dashboard previously created by 0.2.0, 0.3.0, 0.4.0, 0.5.0 or 0.5.1 and your edits to it are retained. Refresh/reopen the Companion app. The notification's **Open** action points to this new dashboard. Your existing dashboards and their contents are not changed. If the preferred URL is already taken, a numbered URL is used instead.
5. Open the **Phone Intercom** dashboard. Its kiosk list shows discovered devices and their availability. Press **Call** beside a ready kiosk, grant microphone access, and answer on the kiosk. You can also call the virtual phone from a kiosk and answer on the card. **Hold to talk** sends your voice while held; release to stop sending. The card also offers **Switch to hands-free**. The phone microphone stays open during the call, so Android may show its microphone indicator even while push-to-talk is released.

Dashboard creation happens once per integration entry; after creation you may edit the dashboard and the integration will not overwrite your edits. It also does not recreate a dashboard that you deliberately delete. If automatic setup cannot complete (for example, your Lovelace resources are managed in YAML), Home Assistant shows a **Phone Intercom setup** notification and records the error in its logs. See **Manual dashboard fallback** below. Existing dashboards/resources are not removed when the integration is unloaded or uninstalled.

## Multiple phones

Add the integration again for each phone. Give each configuration a distinct virtual name, the phone's Companion notification service, and its authorized HA user. Phones may use the same HA user and shared intercom key. Each phone needs a different TCP port; setup suggests the next unused port. If older entries used the same port on different HA addresses, remove and re-add all but one with distinct ports after upgrading. Allow each chosen port on the local network. Each phone gets its own virtual kiosk, call state, notifications and dashboard. Open that phone's dashboard in its Companion app. Existing managed dashboards and their edits are preserved when upgrading.

A manually placed card can select its phone explicitly using the configuration entry ID:

```yaml
type: custom:kiosk-phone-intercom-card
entry_id: YOUR_CONFIG_ENTRY_ID
```

The ID is the entry identifier in Home Assistant's configuration-entry storage (`.storage/core.config_entries`); do not edit that file. A card without `entry_id` automatically selects its managed dashboard's phone, or the only phone authorized for the signed-in user. If several phones share that user and the card is on a different dashboard, set `entry_id` to avoid ambiguity. When automatic dashboard creation fails for multiple entries, the default notification link is shared; set up the matching dashboard or open the appropriate card manually.

## Virtual-kiosk management page

On your LAN, select the virtual phone from the kiosk management page's device dropdown. Its existing LAN address redirects to a small Home Assistant management page. Sign in if prompted; the phone's configured HA user and HA administrators can view it. The dropdown at the top left lists the virtual phone and currently discovered kiosks. Select a kiosk to open that kiosk's own management page; it may ask for its own credentials. The page uses Kiosk Satellite’s original logo, stylesheet, font and theme palette, and also links to your Phone Intercom dashboard. Click the theme icon at the bottom left to cycle through **Light**, **Dark**, and **Auto** (follow your browser’s system theme). Your choice is remembered in the browser on the Home Assistant origin; it does not change the separate theme preference saved by each kiosk’s management page. It does not expose phone battery, camera, or other kiosk features.

The switcher shows kiosks currently discovered by Home Assistant over mDNS. It does not import the saved fleet list from another kiosk, so a saved but offline or undiscoverable kiosk will not appear. Allow mDNS between HA and kiosks as described below. The integration uses the management address advertised by each kiosk when available; otherwise it uses its advertised hostname or IP address and port.

The redirect uses Home Assistant's configured **local URL**. Set it in **Settings → System → Network → Home Assistant URL** to an address the kiosk browser can reach; use a trusted HTTPS URL if available, so the Home Assistant login is protected on your LAN. If no local URL is configured, it uses Home Assistant's automatically selected LAN IP and HA's listening port and protocol. This fallback may be HTTP, which does not protect your login on the LAN, and may not work if HA is only reachable through your proxy. No new add-on, port forwarding, or kiosk WAN exposure is needed. If the page is unavailable, check the HA setup notification and logs for a management panel URL conflict.

## Audio improvements in 0.4.0

The phone can send up to six microphone chunks concurrently rather than waiting for every acknowledgement before sending the next. Up to six more are held in a bounded queue; if the connection falls further behind, the oldest unsent chunks are discarded to avoid unbounded delay. Speech captured just after pressing push-to-talk can wait briefly for the talk acknowledgement, but releasing the button clears unsent speech. The backend preserves audio ordering and rejects speech from an older push-to-talk segment. A 180 ms playback lead buffers normal variation in kiosk-to-phone packet arrival; it increases listening delay by roughly 140 ms relative to the previous 40 ms lead. These changes are intended to reduce skipping, not guarantee uninterrupted audio on every connection.

During a call, expand **Audio diagnostics** on the card. **Audio acknowledgement** is an approximate smoothed time from the phone sending an audio chunk to Home Assistant acknowledging it; it includes processing time and is only measured while speaking. **Microphone chunks dropped** counts chunks discarded by the phone's bounded queue. **Playback restarts** can include ordinary pauses or push-to-talk silence, and **chunks dropped** counts audio discarded because playback was too far behind. These local counters do not measure all packet loss, kiosk microphone problems, or actual sound quality and reset for each call. Compare them during a LAN call and again while away.

The current audio remains uncompressed 16 kHz mono PCM: roughly 256 kbit/s in each active direction before transport overhead, or roughly 341 kbit/s for base64 audio carried over the HA WebSocket before JSON/TLS overhead. A very slow or congested link can still skip or become delayed; compression or a dedicated media transport would need a larger redesign.

## Security and limitations

- **The kiosk-to-Home Assistant leg is unencrypted in this prototype.** Audio and signed tokens are visible to devices on that LAN. Use a trusted isolated LAN. Never expose or port-forward the integration listener or kiosk intercom port to the Internet. Kiosk Intercom **Encrypt communications** must be off to use this bridge; this can affect calls to other kiosks requiring encryption. Restore your previous setting when done testing.
- Any reachable kiosk on an allowed private IPv4 LAN using the **same shared intercom key** can call. There is no per-kiosk allowlist. Holders of the shared key can impersonate another kiosk's name or ID, so share it only with trusted devices. The bridge validates the HMAC signature and rejects replayed tokens; once a call is established it checks the caller's actual source address on signaling and audio. It does not trust caller-supplied address or proxy headers. It accepts source addresses in 10/8, 172.16/12, 192.168/16, 169.254/16, and loopback; other address ranges are not supported.
- Discovery checks each kiosk’s public identity endpoint. If a kiosk advertises an HTTPS remote-admin endpoint, the identity-only probe accepts self-signed certificates without certificate validation; this public probe carries no key or authentication token. The intercom call itself still uses the unencrypted LAN leg described above.
- The phone uses the existing authenticated HA WebSocket over your HA HTTPS connection. The one HA user selected during setup is the only user authorized for the card and calls; that user and HA administrators can view the management page. The shared intercom key is stored in HA configuration-entry storage; protect HA backups and administrator accounts.
- Keep the Companion app in the foreground with the card visible and phone unlocked. Backgrounding, locking, leaving the view, or losing the connection ends or may interrupt a call. Notifications and action delivery are not guaranteed. This is not a native incoming-call screen or background phone service.
- Each configured phone has one authorized HA user and supports one concurrent call; audio only. No video, broadcast, per-kiosk keys, TLS on the kiosk leg, or options editor. To change setup values, remove and re-add the integration. The audio resampler is simple; latency, echo and device routing need real-device testing.
- The ring timeout is 35 seconds, audio connection timeout is 10 seconds after answer, and maximum connected call is 10 minutes. A stale notification may remain after a call, but its decline action is tied to the old call and cannot decline a new one. The notification's Decline works only when the event carries the configured HA user's identity; otherwise use the card.

## New installation

1. Back up HA. Ensure HA is 2026.11.0 or newer. Ensure the HA OS/VM and each kiosk have reachable LAN IPv4 addresses. The HA address must actually be assigned inside the HA VM/container and reachable from the kiosks. In Proxmox, use the HA VM address rather than the Proxmox host address. A NAT-only HA container may need host networking or a different setup for LAN listener and multicast traffic.
2. On each kiosk, enable **Remote Administration**, configure its password, enable **Find other kiosks**, enable **Intercom**, and configure the same strong intercom key. For this prototype, turn off Intercom **Encrypt communications** after reviewing the security warning above. Kiosks and HA must exchange UDP 5353 multicast; cross-VLAN setups may need an mDNS reflector and routing/firewall rules.
3. Confirm your phone can receive its normal HA Companion notification. In **Developer Tools → Actions**, find the action such as `notify.mobile_app_your_phone` and note its name without `notify.`.
4. Unzip the download and copy the folder `custom_components/kiosk_phone_intercom` into HA's configuration directory, resulting in `/config/custom_components/kiosk_phone_intercom/manifest.json`. Restart HA.
5. Open **Settings → Devices & services → Add integration → Kiosk Satellite HomeAssistant Intercom**. Supply the authorized HA user (the account used in Companion), shared intercom key, phone notify service, LAN listener port (default `8767`), and virtual name shown on kiosks. Home Assistant selects its LAN address from its enabled network adapters. If more than one LAN IPv4 network is available, choose the network reachable by your kiosks from the dropdown. No kiosk address, kiosk ID or dashboard URL is required.
6. The integration attempts to add a **Phone Intercom** dashboard and its card resource. Reopen or refresh Companion. On each kiosk, open its intercom roster. The virtual phone should appear within roughly 25–50 seconds and show **Ready**, provided it can reach the bridge and uses the same key and encryption setting. Calls use the kiosk's actual network source address; no kiosk is exposed to the WAN.
7. To call a kiosk, open the **Phone Intercom** dashboard and tap **Call** next to a ready kiosk; grant microphone permission and answer on the kiosk. To test the other direction, call the virtual phone from a kiosk, tap **Open** on the phone notification, unlock if needed, and tap **Answer**. Hold **Hold to talk**, release to listen, and test hands-free and hangup. Check a second kiosk with the same key. A kiosk's own talk mode is separate; if it is set to push-to-talk, its user must hold its talk button as well.
8. From a kiosk management page, select the virtual phone in its device dropdown. Sign in to Home Assistant if needed, and use the new top-left dropdown to return to a discovered kiosk. Set the HA local URL if the redirect is unreachable or uses the wrong protocol.
9. After local testing, turn off phone Wi-Fi and repeat over your existing HA HTTPS/NGINX connection. Ensure your proxy supports the HA WebSocket and suitable timeouts. The intercom LAN port stays internal. See [Home Assistant reverse proxy documentation](https://www.home-assistant.io/integrations/http/#reverse-proxies).

The ZIP is manually installable. It contains `hacs.json` for a future HACS custom repository; HACS cannot add a local ZIP as a repository. Publish the folder to a GitHub repository you control before adding it as a HACS custom repository. This project has not been published to HACS.

## Manual dashboard fallback

If automatic provisioning fails, inspect the Home Assistant logs and the persistent **Phone Intercom setup** notification. In storage resource mode, add `/kiosk_phone_intercom/card.js` as a **JavaScript module** under **Settings → Dashboards → Resources**. In YAML resource mode, add that module to your YAML-managed resources according to your existing Lovelace configuration. Create a dashboard view with a Manual card:

```yaml
type: custom:kiosk-phone-intercom-card
```

For a manual card, include `entry_id` as described under **Multiple phones** if the account has multiple phone entries. For a new entry whose dashboard was not created, notifications fall back to `/lovelace/intercom`; create a view at that path. For an upgraded 0.1.x entry, the previously configured dashboard path remains the fallback. Refresh Companion. To retry automatic creation after correcting the resource configuration, reload the integration. Once an automatically created dashboard has been recorded, it is not regenerated or overwritten.

## Troubleshooting

- **Phone card shows no kiosks:** make sure each kiosk has remote administration, Find other kiosks and intercom enabled. HA must receive kiosk mDNS advertisements on UDP 5353; cross-VLAN traffic may require an mDNS reflector. Wait up to a minute, and verify HA can reach the kiosk admin and advertised intercom ports. Kiosks show a status such as Ready, Different intercom key, Do not disturb, or Encryption mismatch.
- **No virtual phone in the kiosk roster:** wait 50 seconds; verify kiosk remote administration, Find other kiosks, intercom, multicast, and the network adapter enabled under **Settings → System → Network**. The bridge emits periodic announcements and does not implement a full mDNS query responder or saved-fleet registration. Its listener binds to the selected network’s IPv4 address. Use the integration entry’s **Reconfigure** action to choose a different enabled network. Reload the integration after an address change; if the selected subnet or adapter disappears, reconfigure the entry to select an available network. Existing entries without a selection use Home Assistant’s preferred multicast address until reconfigured. Allow kiosk → HA TCP port 8767 (or your chosen port), HA → kiosk's dynamic intercom TCP port, and multicast UDP 5353. The identity endpoint is visible to allowed private LAN addresses and exposes a short key fingerprint, not the key itself.
- **Different key or encryption mismatch:** all participating kiosks must use the exact shared key and match the bridge's unencrypted intercom setting. Do not paste keys into logs or issue reports.
- **No push:** test the phone's `notify.mobile_app_*` action independently and check Android notification permissions. The integration field omits `notify.`.
- **Unauthorized card:** sign into Companion as the user selected at setup. To change the authorized user, remove and re-add the integration.
- **Silent microphone:** hold **Hold to talk** or select hands-free; verify microphone permission, HTTPS, kiosk microphone permission and the kiosk's talk mode. Try headphones or lower volume if there is echo. Test on LAN before cellular.
- **No generated dashboard:** check HA's Phone Intercom setup notification and logs. YAML-managed resources need manual setup as described above. The generated dashboard is created under a unique path and is never overwritten on subsequent reloads.

## Kiosk Satellite assets and license

The `frontend/vendor` directory includes the original Kiosk Satellite management stylesheet and logo by Xavier Larrea, copied without changes from [commit 40ef581](https://github.com/jxlarrea/kiosk-satellite/tree/40ef581f5d8ca3d1755c9fda8ef93570b7a800b4). Kiosk Satellite material is licensed under [CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/); see the included `KIOSK-SATELLITE-LICENSE.txt`. The license restricts commercial use and distribution of modified material. The virtual management page and its controls are separately implemented for this integration; the project is not endorsed by the Kiosk Satellite author.

The Google Sans font files were decoded without modification from the original stylesheet's embedded font data. Their included `GOOGLE-SANS-OFL.txt` describes the font's separate SIL Open Font License.

## Verification and development

Upstream protocol was inspected at [Kiosk Satellite commit 40ef581](https://github.com/jxlarrea/kiosk-satellite/tree/40ef581f5d8ca3d1755c9fda8ef93570b7a800b4). A 0.6.0 local test run passed 38 Python tests covering the token format, discovery, calls in both directions, replay, busy state, sender source binding, call-owner authorization, audio, the push-to-talk gate, management URL validation, access control and the LAN redirect. The discovery test received a Kiosk-style unsolicited mDNS packet on loopback and probed a mock identity endpoint. Simulated management-page tests covered switcher links, unsafe addresses, access errors, refresh, theme switching, browser persistence, and system-theme changes. Simulated card tests covered pointer and keyboard hold/release/cancel, hands-free, delayed acknowledgements, bounded audio queues, playback scheduling and microphone cleanup. A temporary Home Assistant Core 2026.11.3 smoke test of 0.6.0 covered REST setup, automatic resource and dashboard creation, preservation of a conflicting and user-edited dashboard, simulated 0.1.x and 0.2.0 upgrades, authenticated HA WebSocket and management access controls, the LAN-to-panel redirect and static theme assets, a mocked notification service, mDNS discovery, calls in both directions, and multiple ordered audio chunks in flight with a mock kiosk. It did not test a real kiosk management browser, physical sound, multicast reception from a real kiosk on your network, Android, push delivery or a reverse proxy. The local HA environment logged unrelated missing FFmpeg/libturbojpeg camera helpers during startup.

In an isolated Python 3.14 environment with `homeassistant==2026.11.3`, `pytest`, and `pytest-asyncio`:

```sh
python -m pytest -q
python -m tests.ha_smoke
```

The smoke test binds loopback TCP ports and creates a temporary HA configuration. To run the simulated card test, install Node.js and run `npm install` and `npm test`. No tests connect to your Home Assistant instance.
