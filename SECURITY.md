# Security Policy

## Scope

This policy covers the configuration layer, installers, and tooling in `m3lonxd/zen-browser-lite`:

- Installers: `install.sh` (Linux), `install-macos.sh` (macOS), `install.ps1` (Windows)
- AutoConfig loader and timed tab unloader: `src/autoconfig.js`, `src/zen-lite.cfg`
- Default preference profiles: `src/prefs/lite.js`, `src/prefs/max.js`

Upstream [Zen Browser](https://github.com/zen-browser/desktop) binaries and Mozilla Gecko security issues are governed by their respective upstream security policies.

## Security Boundaries & Architecture

### 1. AutoConfig JS (`src/autoconfig.js` and `src/zen-lite.cfg`)

- `src/autoconfig.js` (installed to `defaults/pref/autoconfig.js`) sets `general.config.filename` to `"zen-lite.cfg"`, `general.config.obscure_value` to `0`, and `general.config.sandbox_enabled` to `false`.
- Disabling the AutoConfig sandbox is required so `src/zen-lite.cfg` (`zenLiteUnloader`) can access Firefox chrome APIs (`Services.prefs`, `Services.wm`, `Services.obs`, `Cc`, `Ci`, and `gBrowser.discardBrowser`) across open browser windows.
- `src/zen-lite.cfg` runs once per browser startup with chrome privileges. It only inspects tab state and unloads idle background tabs via unforced `gBrowser.discardBrowser(tab)` (respecting `beforeunload` handlers, selected/split-view tabs, media playback/sharing, Picture-in-Picture, loading tabs, Glance/empty Zen placeholders, and pinned/Essential tabs unless `zenlite.unloader.include-pinned` is `true`). It does not read page content, write files, or make network calls.
- Removing `defaults/pref/autoconfig.js` or setting `zenlite.unloader.enabled` to `false` in `about:config` disables the timed unloader.

### 2. User Profile & Default Preferences Scope

- Both tiers install `browser/defaults/preferences/zen-lite-prefs.js` as *default* (`pref(...)`) preferences rather than editing any user profile (`prefs.js` / `user.js`). User settings in `about:config` or Settings always take precedence, and uninstalling (`--uninstall` / `-Uninstall`) never modifies or removes browser profiles (`~/.zen`, `%APPDATA%\zen\Profiles`, `~/Library/Application Support/zen/Profiles`).
- Installers verify the `.zen-lite-install` marker (and `# zen-lite-launcher` tag on Linux/macOS launchers) before replacing or uninstalling an installation directory.
- **`lite` vs `max` Site Isolation Trade-off:**
  - `lite` (default) keeps Fission site isolation enabled (`fission.autostart` stays `true`, `dom.ipc.processCount.webIsolated` set to `1`).
  - `max` explicitly disables site isolation (`pref("fission.autostart", false)` and `pref("dom.ipc.processCount", 4)`), allowing different origins to share content processes. Do not use `max` when accessing sensitive accounts alongside untrusted websites in the same browser.

### 3. Release Verification & macOS Re-Signing

- Network installs download unmodified official Zen archives solely from `https://github.com/zen-browser/desktop/releases/download/...` and verify their SHA-256 digests against the GitHub Releases API before unpacking.
- On Windows, if neither 7-Zip nor `tar.exe` can unpack `zen.installer.exe`, `install.ps1` downloads `7zr.exe` (`26.06`) from `https://github.com/ip7z/7zip/releases/download/26.06/7zr.exe` and verifies its pinned SHA-256 digest (`e80db2dad715a6c5adabe292d31ed54e11f4e9b99ca349827b50573b175891bc`).
- Local-archive flags (`--zen-tarball`, `--zen-dmg`, `-ZenInstaller`) intentionally skip SHA-256 verification for offline/CI testing; only supply archives from trusted sources.
- On macOS, adding files inside `Zen Browser Lite.app` invalidates Zen's upstream code signature, so `install-macos.sh` runs `xattr -cr` and re-signs the copy locally with an ad-hoc signature (`codesign --force --deep --sign -`).

## Reporting a Vulnerability

Please report security vulnerabilities privately via GitHub Security Advisories instead of opening a public issue:

- <https://github.com/m3lonxd/zen-browser-lite/security/advisories/new>

Include the affected platform/script or configuration file, reproduction steps, and security impact.
