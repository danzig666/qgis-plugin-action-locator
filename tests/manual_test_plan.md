# Manual integration test plan

## Test environments

Run the complete plan in:

1. A supported QGIS 3 release using PyQt5/Qt 5.
2. A QGIS 4 release using PyQt6/Qt 6.

Use a new profile in each environment. Record the QGIS, Qt, Python, operating
system, and Plugin Action Locator versions. Keep the **Log Messages** panel
open on the `PluginActionLocator` tag while testing.

Install several Python plugins with nested menus and toolbar commands. If
available, also install one compiled/C++ plugin. A source plugin that supplies
a disabled or checkable action is useful. Plugin Reloader is useful but not
required.

## Installation and registration

1. Place the `plugin_action_locator` directory in the clean profile's
   `python/plugins` directory, or install a correctly rooted ZIP.
2. Enable **Plugin Action Locator** in Plugin Manager. Confirm QGIS remains
   responsive and no critical registration error is logged.
3. Open Locator settings and verify **Plugin actions** appears twice with
   prefixes `plug` and `plg`.
4. Type only `plug`. Record the result count and several sample results.
5. Type only `plg`. Confirm the catalogue and ordering match `plug` (subject
   only to actions whose state changed between searches).

## Search behavior

6. Search a known action using its exact case and confirm it appears as
   `Plugin name - Function path`.
7. Repeat the search in uppercase or lowercase and confirm the same result.
8. Search using a substring from the middle of its action label.
9. Search using two partial tokens, such as `ring buf`.
10. Reverse the two tokens, such as `buf ring`, and confirm the result remains.
11. Search using part of the plugin name rather than the function name.
12. Search for an accented/non-ASCII action with different letter case when an
    appropriate localized plugin is available.
13. Search a tooltip, status-tip, or object-name term not present in the
    visible title where a test plugin exposes one.

## Discovery and deduplication

14. Open a plugin with nested Plugins-menu submenus. Confirm results preserve
    useful paths such as `Import > Import from CSV`.
15. Identify one command shown in both the Plugins menu and a toolbar. Confirm
    it appears once and that its menu path is retained.
16. Confirm a toolbar-only plugin action is found.
17. Confirm plugin actions added to standard Raster, Vector, Database, or Web
    toolbars are found.
18. Confirm an action on a custom plugin-created toolbar is found and has the
    metadata plugin name, or a readable toolbar-name fallback.
19. Search ordinary core actions such as Pan, Save Project, Zoom In, and
    Identify Features. Confirm they are not returned.
20. When available, confirm actions from a loaded compiled/C++ plugin are
    found. Note that toolbar-only ownership may use the toolbar title.

## Trigger semantics

21. Activate a result for a dialog command. Confirm it opens the same dialog
    as clicking the source menu or toolbar action.
22. Activate a map-tool command. Confirm the same map tool becomes active.
23. Activate a checkable action. Confirm its checked state and associated UI
    behavior change normally; activate it again and confirm normal toggling.
24. If the source plugin records action signals, confirm there is exactly one
    normal `triggered` activation and no alternative command path.
25. Find a disabled action. Confirm the result description begins
    **Currently unavailable**. Select it and confirm a non-blocking message-bar
    warning appears without an exception or state change.

## Dynamic changes and stale results

26. Enable a third-party plugin while QGIS remains open. Wait at least one
    second, search, and confirm its actions appear.
27. Keep a locator result visible, then disable its source plugin. Activate the
    old result and confirm a non-blocking stale/unavailable warning appears.
    Search again after one second and confirm the removed actions disappear.
28. Re-enable the plugin and confirm its actions return without duplicates.
29. Reload a plugin using Plugin Reloader. Confirm the old action wrappers are
    not triggered, fresh results work, and result counts do not grow.
30. If a test plugin can dynamically add/remove a toolbar, menu action, or
    change action text/enabled state, perform each change and confirm the next
    search after one second reflects it.

## Lifecycle cleanup

31. Disable Plugin Action Locator in Plugin Manager. Confirm both `plug` and
    `plg` disappear from Locator settings and searches no longer invoke them.
32. Inspect the log for deregistration errors.
33. Re-enable Plugin Action Locator. Confirm exactly two filter entries return
    and catalogue results are not duplicated.
34. Repeat the unload/reload cycle three times to check for leaked filters or
    stale QAction references.

## Performance and resilience

35. With many plugins enabled, type a search character by character. Confirm
    Locator remains responsive and scans occur at most after the short cache
    interval, not for every keystroke.
36. If possible, introduce a test action whose accessors raise an exception.
    Confirm other actions remain searchable and a warning is logged.
37. Review all result labels for empty values, pure submenu containers,
    embedded toolbar widgets, or `Plugin - Plugin`. Record any source plugin
    lacking sufficient metadata for a better fallback.

## Pass criteria

The build passes when both aliases expose the same current catalogue; all
case, substring, multi-token, nested-menu, toolbar, deduplication, core
exclusion, activation, disabled, stale-action, and lifecycle checks pass on
both the QGIS 3/PyQt5 and QGIS 4/PyQt6 environments. Any crash, activation of
the wrong command, leaked filter, or listed core action is a release blocker.
