# Third-party notices

Original project material is copyright © 2026 Nathan Borup and project
contributors and is licensed under [CC BY-NC-SA 4.0](LICENSE). The project
license applies only to material its copyright holders are entitled to license. The following third-party materials retain their own licenses and
are not relicensed by this project. Check their individual terms before
redistributing or modifying them.

## Kiosk Satellite remote interface assets

- Files: `frontend/vendor/kiosk-satellite-app.css` and
  `frontend/vendor/kiosk-satellite-mark.svg`.
- Copyright: © 2026 Xavier Larrea.
- Source: [Kiosk Satellite, commit 40ef581f5d8ca3d1755c9fda8ef93570b7a800b4](https://github.com/jxlarrea/kiosk-satellite/tree/40ef581f5d8ca3d1755c9fda8ef93570b7a800b4),
  specifically [`app/remote-ui/static/app.css`](https://github.com/jxlarrea/kiosk-satellite/blob/40ef581f5d8ca3d1755c9fda8ef93570b7a800b4/app/remote-ui/static/app.css)
  and [`app/assets/branding/mark.svg`](https://github.com/jxlarrea/kiosk-satellite/blob/40ef581f5d8ca3d1755c9fda8ef93570b7a800b4/app/assets/branding/mark.svg).
- License: [CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/).
  The upstream notice is reproduced unchanged in
  [`frontend/vendor/KIOSK-SATELLITE-LICENSE.txt`](frontend/vendor/KIOSK-SATELLITE-LICENSE.txt).
- Changes: these two files are unmodified byte-for-byte copies of the files at
  that commit. The stylesheet includes embedded fonts, which are separately
  licensed as described below.

The upstream license references a plugin permission; the original text at that
commit is included as [`frontend/vendor/PLUGIN-EXCEPTION.md`](frontend/vendor/PLUGIN-EXCEPTION.md).
Its presence here does not assert that this integration or the bundled assets
qualify for that permission. The upstream license limits commercial use and
sharing adaptations of the Kiosk Satellite material; the project's license does
not grant rights to alter or relicense those files. `frontend/management.js` also reproduces theme color values and sequences
from the upstream stylesheet; this notice does not grant rights in any upstream
expression there. Whether other reuse of the upstream interface constitutes an
adaptation is not determined by this notice. Kiosk Satellite names and
branding may also be subject to separate trademark rights.

## Google Sans font files

- Files: `frontend/vendor/google-sans-latin.woff2`,
  `frontend/vendor/google-sans-latin-ext.woff2`, and
  `frontend/vendor/google-sans-cyrillic.woff2`; copies of these font data are
  also embedded in the Kiosk Satellite stylesheet.
- Copyright: © 2025 The Google Sans Project Authors
  ([Google Sans](https://github.com/googlefonts/googlesans)).
- License: SIL Open Font License 1.1; the complete notice is in
  [`frontend/vendor/GOOGLE-SANS-OFL.txt`](frontend/vendor/GOOGLE-SANS-OFL.txt).
- Source and changes: the three binary font subsets were decoded from data URIs
  in the Kiosk Satellite stylesheet identified above. Their bytes match the
  embedded font data; the font files were not otherwise changed.

## Feather Icons

- Material: the moon icon path used in `frontend/management.js` matches the
  [Feather Icons moon icon](https://github.com/feathericons/feather/blob/main/icons/moon.svg),
  with presentation adjusted for this interface.
- Copyright: © 2013–2023 Cole Bemis.
- License: MIT; the complete notice is in
  [`frontend/vendor/FEATHER-ICONS-LICENSE.txt`](frontend/vendor/FEATHER-ICONS-LICENSE.txt).
