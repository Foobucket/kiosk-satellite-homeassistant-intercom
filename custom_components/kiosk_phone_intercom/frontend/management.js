/** A small HA-authenticated management view for the virtual kiosk. */
const KIOSK_FONT_ROOT = '/kiosk_phone_intercom/vendor';
// The font files and original Kiosk Satellite stylesheet are shipped unchanged.
if (typeof FontFace !== 'undefined' && document.fonts && !window.__kioskPhoneFontsRegistered) {
  window.__kioskPhoneFontsRegistered = true;
  for (const [name, range] of [
    ['latin', 'U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD'],
    ['latin-ext', 'U+0100-02BA, U+02BD-02C5, U+02C7-02CC, U+02CE-02D7, U+02DD-02FF, U+0304, U+0308, U+0329, U+1D00-1DBF, U+1E00-1E9F, U+1EF2-1EFF, U+2020, U+20A0-20AB, U+20AD-20C0, U+2113, U+2C60-2C7F, U+A720-A7FF'],
    ['cyrillic', 'U+0301, U+0400-045F, U+0490-0491, U+04B0-04B1, U+2116']
  ]) document.fonts.add(new FontFace('Kiosk Phone Google Sans', `url(${KIOSK_FONT_ROOT}/google-sans-${name}.woff2)`, {style:'normal', weight:'400 700', unicodeRange:range}));
}
class KioskPhoneManagement extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({mode: 'open'});
    const upstreamStyle = document.createElement('link');
    upstreamStyle.rel = 'stylesheet';
    upstreamStyle.href = '/kiosk_phone_intercom/vendor/kiosk-satellite-app.css';
    this.shadowRoot.append(upstreamStyle);
    this._hass = null;
    this._data = null;
    this._error = '';
    this._loading = false;
    this._timer = null;
    try { this._theme = localStorage.getItem('kiosk_phone_intercom_theme') || 'light'; }
    catch (_) { this._theme = 'light'; }
    if (!['light','dark','auto'].includes(this._theme)) this._theme = 'light';
    this._media = typeof matchMedia === 'function' ? matchMedia('(prefers-color-scheme: dark)') : null;
    this._themeChange = () => this._applyTheme();
  }
  set hass(value) {
    const first = !this._hass;
    this._hass = value;
    if (first && this.isConnected) this._load();
  }
  connectedCallback() {
    this._render();
    this._media?.addEventListener?.('change', this._themeChange);
    this._load();
    this._timer = setInterval(() => this._load(), 10000);
  }
  disconnectedCallback() {
    this._media?.removeEventListener?.('change', this._themeChange);
    clearInterval(this._timer);
    this._timer = null;
  }
  async _load() {
    if (!this.isConnected || !this._hass || this._loading) return;
    this._loading = true;
    try {
      const entryId = new URLSearchParams(window.location.search).get('entry_id');
      const data = await this._hass.callWS({type:'kiosk_phone_intercom/management', ...(entryId ? {entry_id:entryId} : {})});
      if (!this.isConnected) return;
      this._data = data;
      this._error = '';
    } catch (error) {
      if (!this.isConnected) return;
      this._data = null;
      this._error = error.message || String(error);
    } finally {
      this._loading = false;
      if (this.isConnected) this._render();
    }
  }
  _render() {
    const open = this.shadowRoot.querySelector('details.switcher')?.open || false;
    const root = document.createElement('div');
    root.className = 'management-view';
    root.innerHTML = `<style>
      :host{--bg:#f5f4f2;--surface:#fff;--surface-2:#e8e6e1;--surface-high:#efede9;--border:#e3e0da;--divider:#e3e0da;--outline:#b4b1ab;--text:#444;--muted:#5d6066;--primary:#488284;--accent:#44686c;--ok:#56814f;--warn:#9c742a;--error:#a9501f;color-scheme:light;display:block;min-height:100vh;background:var(--bg);color:var(--text);font:15px/1.5 'Kiosk Phone Google Sans',system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;-webkit-font-smoothing:antialiased}
      :host([data-theme="dark"]){--bg:#202124;--surface:#2a2b2f;--surface-2:#37383d;--surface-high:#303136;--border:#3c3e43;--divider:#3c3e43;--outline:#5f6368;--text:#e8eaed;--muted:#b6babf;--primary:#488284;--accent:#7aa6aa;--ok:#749c6f;--warn:#ce9c3e;--error:#d97e4c;color-scheme:dark}
      *{box-sizing:border-box}.shell{min-height:100vh;display:flex}.sidebar{width:360px;flex:none;min-height:100vh;border-right:1px solid var(--border);display:flex;flex-direction:column}.brand{display:flex;align-items:center;gap:12px;padding:22px 24px 16px}.mark{width:40px;height:42px;flex:none}.brand-text{min-width:0}.brand-title{font-size:18px;font-weight:700;line-height:1.25}.dot{display:inline-block;width:9px;height:9px;border-radius:50%;background:#7d8188;margin-left:4px;vertical-align:middle}.dot.online{background:var(--ok)}
      .switcher{position:relative}.switcher summary{list-style:none;cursor:pointer;display:inline-flex;align-items:center;gap:5px;margin-left:-6px;padding:2px 6px;border-radius:999px;font-size:14px;font-weight:500;line-height:1.3}.switcher summary::-webkit-details-marker{display:none}.switcher summary:hover{background:var(--surface-2)}.switcher summary:focus-visible,a:focus-visible{outline:2px solid var(--accent);outline-offset:3px}.chevron{font-size:12px;color:var(--muted)}
      .menu{position:absolute;z-index:4;top:calc(100% + 10px);left:-52px;width:min(370px,calc(100vw - 32px));max-height:60vh;overflow:auto;background:var(--surface-high);border:1px solid var(--border);border-radius:20px;box-shadow:0 12px 40px #0008;padding:14px}.menu h2{font-size:16px;font-weight:600;margin:3px 10px 8px}.menu-note{font-size:13px;color:var(--muted);margin:0 10px 8px}.device{display:block;border-radius:12px;padding:11px 10px;color:inherit;text-decoration:none}.device:hover{background:var(--surface-2)}.device .name{font-size:15px;font-weight:600;overflow-wrap:anywhere}.device .description{font-size:13px;color:var(--muted);margin-top:2px;overflow-wrap:anywhere}.self{cursor:default}.self:hover{background:transparent}.empty{font-size:13px;color:var(--muted);padding:8px 10px}
      .nav{padding:24px 10px;flex:1}.nav-item{display:flex;align-items:center;gap:16px;border-radius:24px;background:var(--surface-2);padding:14px 16px}.nav-icon{display:grid;place-items:center;width:40px;height:40px;border-radius:50%;background:var(--error);color:white;flex:none}.nav-icon svg,.page-icon{width:22px;height:22px}.nav-name{font-size:16px;font-weight:600}.nav-desc{font-size:13px;color:var(--muted)}.section-label{font-size:12px;letter-spacing:.1em;font-weight:600;color:var(--muted);margin:22px 16px 0}.side-note{font-size:13px;color:var(--muted);margin:12px 16px;line-height:1.5}
      main{flex:1;min-width:0;padding:17px 22px 60px}.main-inner{max-width:890px}.page-title{display:flex;align-items:center;gap:14px;margin:0 4px 26px;font-size:24px;line-height:1.3;font-weight:600}.page-icon{flex:none}.intro{color:var(--muted);margin:-12px 4px 20px}.grid{display:grid;grid-template-columns:minmax(0,1fr);gap:16px}.card{background:var(--surface);border-radius:24px;padding:20px}.card h2{font-size:17px;font-weight:600;margin:0 0 3px}.hint{color:var(--muted);font-size:14px;line-height:1.5}.card-row{display:flex;align-items:center;justify-content:space-between;gap:20px;min-height:50px}.card-row+.card-row{border-top:1px solid var(--border);margin-top:16px;padding-top:16px}.value{font-size:14px;font-weight:600;white-space:nowrap}.call-state-indicator{display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--ok);margin-right:7px}.link{display:inline-flex;align-items:center;justify-content:center;border:1px solid var(--outline);border-radius:999px;padding:10px 22px;color:var(--text);text-decoration:none;font-size:14px;font-weight:600;white-space:nowrap}.link:hover{background:var(--surface-2)}.error{color:var(--error);line-height:1.5;margin:0 4px 16px}.error:empty{display:none}
      .side-foot{padding:10px 16px 14px}.theme-button{width:40px;height:40px;border:0;border-radius:50%;display:grid;place-items:center;background:transparent;color:var(--muted);cursor:pointer}.theme-button:hover{background:var(--surface-2);color:var(--text)}.theme-button:focus-visible{outline:2px solid var(--accent);outline-offset:2px}.theme-button svg{width:22px;height:22px}
      @media(max-width:700px){.shell{display:block}.sidebar{width:auto;min-height:0;border-right:0;border-bottom:1px solid var(--border)}.brand{padding:16px}.nav{padding:0 12px 12px}.nav-item{padding:9px 12px}.nav-icon{width:36px;height:36px}.nav-desc,.section-label,.side-note{display:none}main{padding:22px 16px 45px}.page-title{font-size:22px;margin-bottom:23px}.card{padding:18px}.card-row{align-items:flex-start;flex-wrap:wrap}.menu{left:-50px}.side-foot{padding:0 16px 12px}}
    </style><div class="shell"><aside class="sidebar"><header class="brand"><img class="mark" src="/kiosk_phone_intercom/vendor/kiosk-satellite-mark.svg" alt=""><div class="brand-text"><div class="brand-title">Virtual kiosk <span class="dot" aria-hidden="true"></span></div><details class="switcher"><summary aria-label="Switch kiosk"><span class="current">Loading…</span><span class="chevron" aria-hidden="true">⌄</span></summary><div class="menu"><h2>Switch kiosk</h2><p class="menu-note">Select a kiosk to open its management page.</p><div class="device-list"></div></div></details></div></header><nav class="nav" aria-label="Management"><div class="nav-item" aria-current="page"><div class="nav-icon" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/></svg></div><div><div class="nav-name">Overview</div><div class="nav-desc">Virtual intercom</div></div></div><div class="section-label">PHONE INTERCOM</div><p class="side-note">This virtual kiosk connects your phone to your intercom.</p></nav><div class="side-foot"><button type="button" class="theme-button" aria-label="Change theme"></button></div></aside><main><div class="main-inner"><h1 class="page-title"><svg class="page-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/></svg>Overview</h1><p class="intro">Manage your virtual kiosk and intercom connection.</p><div class="error" role="status"></div><div class="grid"><section class="card"><div class="card-row"><div><h2>Intercom</h2><div class="hint">Calls connect through Home Assistant.</div></div><div class="value"><span class="call-state-indicator" aria-hidden="true"></span><span class="call-state">Loading…</span></div></div><div class="card-row"><div><h2>Phone Intercom dashboard</h2><div class="hint">Open the dashboard to place and answer calls.</div></div><a class="link dashboard-link">Open dashboard</a></div></section><section class="card"><div class="card-row"><div><h2>Other kiosks</h2><div class="hint">Use the device name at the top left to switch management pages.</div></div><div class="value count">—</div></div></section></div></div></main></div>`;
    const picker = root.querySelector('details.switcher');
    picker.open = open;
    const error = root.querySelector('.error');
    error.textContent = this._error ? `Unable to load management details: ${this._error}` : '';
    const grid = root.querySelector('.grid');
    if (!this._data) {
      grid.remove();
      root.querySelector('.current').textContent = this._error ? 'Unavailable' : 'Loading…';
      this._replaceView(root);
      this._wireTheme();
      return;
    }
    const d = this._data;
    root.querySelector('.dot').classList.add('online');
    root.querySelector('.current').textContent = d.name || 'Phone';
    const states = {idle:'Ready', ringing:'Incoming call', calling:'Calling', connecting:'Connecting', in_call:'In a call'};
    root.querySelector('.call-state').textContent = states[d.state] || 'Unavailable';
    const kiosks = Array.isArray(d.kiosks) ? d.kiosks : [];
    root.querySelector('.count').textContent = `${kiosks.length} discovered`;
    const dashboard = root.querySelector('.dashboard-link');
    if (typeof d.dashboard_path === 'string' && d.dashboard_path.startsWith('/') && !d.dashboard_path.startsWith('//')) {
      dashboard.href = d.dashboard_path;
    } else { dashboard.removeAttribute('href'); }
    const list = root.querySelector('.device-list');
    const self = document.createElement('div'); self.className = 'device self';
    const selfName = document.createElement('div'); selfName.className='name'; selfName.textContent = d.name || 'Phone';
    const selfDesc = document.createElement('div'); selfDesc.className='description'; selfDesc.textContent = 'This device · Virtual kiosk';
    self.append(selfName, selfDesc); list.append(self);
    for (const kiosk of kiosks) {
      const origin = this._safeOrigin(kiosk.origin);
      if (!origin) continue;
      const row = document.createElement('a'); row.className='device'; row.href = `${origin}/#dashboard`;
      const name = document.createElement('div'); name.className='name'; name.textContent = kiosk.name || kiosk.id || 'Kiosk';
      const desc = document.createElement('div'); desc.className='description';
      const host = new URL(origin).host;
      desc.textContent = host + (kiosk.version ? ` · ${kiosk.version}` : '');
      row.append(name, desc); list.append(row);
    }
    if (!kiosks.length) {
      const empty = document.createElement('div'); empty.className='empty'; empty.textContent='No other kiosks discovered yet.'; list.append(empty);
    }
    this._replaceView(root);
    this._wireTheme();
  }
  _replaceView(root) {
    const previous = this.shadowRoot.querySelector('.management-view');
    if (previous) previous.replaceWith(root);
    else this.shadowRoot.append(root);
  }
  _wireTheme() {
    const button = this.shadowRoot.querySelector('.theme-button');
    if (!button) return;
    button.addEventListener('click', () => {
      const order = ['light', 'dark', 'auto'];
      this._theme = order[(order.indexOf(this._theme) + 1) % order.length];
      try { localStorage.setItem('kiosk_phone_intercom_theme', this._theme); } catch (_) {}
      this._applyTheme();
    });
    this._applyTheme();
  }
  _applyTheme() {
    const dark = this._theme === 'dark' || (this._theme === 'auto' && !!this._media?.matches);
    this.dataset.theme = dark ? 'dark' : 'light';
    const button = this.shadowRoot.querySelector('.theme-button');
    if (!button) return;
    const label = `Theme: ${this._theme[0].toUpperCase() + this._theme.slice(1)}. Click to change.`;
    button.title = label;
    button.setAttribute('aria-label', label);
    const shape = this._theme === 'light' ? '<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M4.9 4.9l1.4 1.4m11.4 11.4 1.4 1.4M2 12h2m16 0h2M4.9 19.1l1.4-1.4m11.4-11.4 1.4-1.4"/>' : this._theme === 'dark' ? '<path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/>' : '<circle cx="12" cy="12" r="9"/><path d="M12 3a9 9 0 0 1 0 18z" fill="currentColor" stroke="none"/>';
    button.innerHTML = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${shape}</svg>`;
  }
  _safeOrigin(value) {
    try {
      const u = new URL(value);
      if (!['http:', 'https:'].includes(u.protocol) || u.username || u.password || u.pathname !== '/' || u.search || u.hash) return '';
      return u.origin;
    } catch (_) { return ''; }
  }
}
customElements.define('kiosk-phone-management', KioskPhoneManagement);
