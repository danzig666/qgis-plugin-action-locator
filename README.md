<p align="center">
  <img src="icon.svg" width="96" alt="Plugin Action Locator icon">
</p>

<h1 align="center">Plugin Action Locator</h1>

<p align="center">
  <b>Find and run any plugin command from the QGIS Locator bar.</b><br>
  Stop digging through the Plugins menu and a dozen toolbars – just press <kbd>Ctrl</kbd>+<kbd>K</kbd> and type.
</p>

<p align="center">
  <img alt="QGIS 3.22+" src="https://img.shields.io/badge/QGIS-3.22%2B-589632?logo=qgis&logoColor=white">
  <img alt="QGIS 4" src="https://img.shields.io/badge/QGIS%204-ready-589632?logo=qgis&logoColor=white">
  <img alt="Qt5 and Qt6" src="https://img.shields.io/badge/Qt-5%20%7C%206-41cd52?logo=qt&logoColor=white">
  <img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-blue">
  <a href="https://github.com/danzig666/qgis-plugin-action-locator/actions/workflows/tests.yml"><img alt="Tests" src="https://github.com/danzig666/qgis-plugin-action-locator/actions/workflows/tests.yml/badge.svg"></a>
</p>

---

## What it does

Plugin Action Locator adds two Locator filters, **`plug`** and **`plg`**
(same results, pick whichever you type faster). They search every command
that your loaded plugins expose:

- the **Plugins menu**, including nested submenus,
- **plugin toolbars** (the Plugins, Raster, Vector, Database and Web toolbars,
  and any toolbar a plugin creates),
- plugin actions a plugin has placed on built-in QGIS toolbars.

Choosing a result calls the plugin's own `QAction.trigger()`, so the command
behaves exactly as if you had clicked it: same dialog, same map tool, same
checkable state.

```text
plug buffer          → Multiple Ring Buffer
plg qms              → QuickMapServices - Search QMS
plug export pdf      → every plugin command mentioning "export" and "pdf"
plug                 → list all indexed plugin actions
```

Results read `Plugin name - Function path`, with the menu/toolbar location and
shortcut in the description:

```text
QuickMapServices - Search QMS
Network Tools - Analysis > Network > Shortest Path      Plugins menu: Network Tools > Analysis > …
DB Manager - DB Manager                                 Toolbar: Database Toolbar
```

## Features

- **Fast, fuzzy-ish search** – case-insensitive, Unicode-normalized
  (NFKC + casefold), matches substrings in plugin names, menu paths, tooltips,
  status tips, object names and toolbar titles. Multiple words may appear in
  any order: `ring buf` finds *Multiple Ring Buffer*.
- **Smart ranking** – exact and prefix matches on the command name first, then
  plugin name, then anything else.
- **Plugin actions only** – core QGIS commands (digitizing, labeling, snapping,
  annotations, panel toolbars, …) are left to QGIS's own *Actions* locator.
- **No duplicates** – an action that sits in both a menu and a toolbar shows
  up once, with the more descriptive menu path.
- **Always current** – the catalogue is rebuilt at most every 0.75 s on
  demand, so enabling, disabling or reloading plugins is picked up instantly.
- **Safe** – disabled actions are shown as *Currently unavailable* and are not
  triggered; results from a plugin that has since been unloaded are refused
  with a friendly message.
- **QGIS 3 and QGIS 4** – one code base for PyQt5/Qt5 and PyQt6/Qt6.

## Installation

### From a release ZIP (recommended)

1. Download `plugin_action_locator-<version>.zip` from the
   [latest release](https://github.com/danzig666/qgis-plugin-action-locator/releases/latest).
2. In QGIS: **Plugins ▸ Manage and Install Plugins… ▸ Install from ZIP**,
   choose the file, click **Install Plugin**.

### From source

Copy (or symlink) this folder as `plugin_action_locator` into your profile's
plugin directory, restart QGIS and enable it in the Plugin Manager.

| OS      | QGIS 3 profile plugins folder | QGIS 4 profile plugins folder |
|---------|-------------------------------|-------------------------------|
| Windows | `%APPDATA%\QGIS\QGIS3\profiles\default\python\plugins` | `%APPDATA%\QGIS\QGIS4\profiles\default\python\plugins` |
| Linux   | `~/.local/share/QGIS/QGIS3/profiles/default/python/plugins` | `~/.local/share/QGIS/QGIS4/profiles/default/python/plugins` |
| macOS   | `~/Library/Application Support/QGIS/QGIS3/profiles/default/python/plugins` | `~/Library/Application Support/QGIS/QGIS4/profiles/default/python/plugins` |

(*Settings ▸ User Profiles ▸ Open Active Profile Folder* shows the exact path.)

## Usage

1. Click the Locator box in the bottom-left corner, or press <kbd>Ctrl</kbd>+<kbd>K</kbd>.
2. Type `plug ` (or `plg `) followed by part of the command name.
3. Pick a result with the arrow keys and press <kbd>Enter</kbd>.

## Compatibility

| QGIS                | Qt / PyQt | Status |
|---------------------|-----------|--------|
| 4.4                 | Qt 6.11 / PyQt6 | ✅ tested (automated integration test) |
| 3.44 LTR            | Qt 5.15 / PyQt5 | ✅ tested (automated integration test) |
| 3.22 – 3.42         | Qt 5      | expected to work (same APIs) |

All Qt imports go through `qgis.PyQt`; small helpers in `compatibility.py`
bridge the differences (QAction module, scoped enums, `QgsLocatorResult.userData`
attribute vs. method, `QAction.menu()` vs. `QMenu.menuInAction()`, SIP).

## Limitations

- Toolbar widgets that are not `QAction`s (combo boxes, spin boxes, custom
  widgets) cannot be triggered and are skipped.
- Toolbars embedded inside dock panels are not scanned.
- Context menus that a plugin builds only when opened are not visible to the
  scanner.
- Actions with very little metadata may get a generic owner name (e.g. the
  toolbar title).

## Troubleshooting

- **No `plug` results** – check that the plugin is enabled, and look at
  *View ▸ Panels ▸ Log Messages ▸ PluginActionLocator*.
- **"This plugin action is no longer available"** – the source plugin was
  unloaded or reloaded; search again.
- **A command is missing** – it must be a visible `QAction` in the Plugins
  menu or on a toolbar. Commands on built-in QGIS toolbars are listed only when
  a loaded Python plugin holds a reference to them.

## Development

```text
plugin_action_locator/
├── __init__.py                 classFactory entry point
├── metadata.txt
├── plugin_action_locator.py    lifecycle and filter registration
├── locator_filter.py           Locator results and activation
├── action_catalog.py           GUI discovery, cache, resolution
├── compatibility.py            QGIS 3/4, Qt 5/6, SIP helpers
├── catalog_logic.py            pure deduplication and stable keys
├── ranking.py                  pure matching and ranking
├── text_utils.py               pure text cleanup and normalization
└── tests/
    ├── test_*.py               pure unit tests (no QGIS needed)
    ├── manual_test_plan.md
    └── qgis_integration/       automated in-QGIS test (Windows)
```

**Unit tests** (standard library only, no QGIS required), from the folder
*containing* `plugin_action_locator`:

```bash
python -m unittest discover -s plugin_action_locator/tests -t .
```

**Integration test** – starts a real QGIS with a throw-away profile, loads a
dummy plugin with menu, submenu, toolbar, disabled and core-toolbar actions,
exercises search, ranking, deduplication, triggering (directly and through a
real `QgsLocator`), stale-result handling and unload/reload, then prints a JSON
report:

```powershell
.\tests\qgis_integration\run_qgis.ps1 -Version "QGIS 4.4.0"
.\tests\qgis_integration\run_qgis.ps1 -Version "QGIS 3.44.9"
```

**Packaging** – the release ZIP contains a single top-level
`plugin_action_locator/` folder without `tests/`, `.git*` or `.github/`. The
GitHub Actions workflow builds and attaches it automatically when a `v*` tag
is pushed.

## License

[MIT](LICENSE)
