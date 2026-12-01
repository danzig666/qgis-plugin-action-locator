# -*- coding: utf-8 -*-
"""GUI-thread discovery and lifecycle management for plugin QActions."""

from __future__ import unicode_literals

import time

from .catalog_logic import (
    ActionCandidate,
    deduplicate_candidates,
    is_self_plugin_package,
    stable_action_key,
)
from .compatibility import (
    QAction,
    QMenu,
    QToolBar,
    QWidgetAction,
    action_is_attached,
    action_menu,
    is_action,
    is_deleted,
    log_message,
    object_identity,
)
from .text_utils import (
    best_action_label,
    clean_display_text,
    normalize_text,
    readable_object_name,
)


EXCLUDE_HIDDEN_ACTIONS = True
DEFAULT_CACHE_LIFETIME_SECONDS = 0.75
MAX_PLUGIN_OBJECTS_EXAMINED = 500
MAX_PLUGIN_OBJECT_DEPTH = 3
MAX_CONTAINER_ITEMS = 100
SELF_OBJECT_NAME_PREFIX = "PluginActionLocator_"

# Public iface.action* accessors identify almost all core commands. These names
# conservatively cover a few historically awkward actions without using text.
CORE_ACTION_OBJECT_NAME_DENYLIST = frozenset((
    "mActionPan",
    "mActionZoomIn",
    "mActionZoomOut",
    "mActionIdentify",
    "mActionManagePlugins",
    "mActionOpenProject",
    "mActionSaveProject",
    "mActionShowPythonDialog",
    "mActionNewProject",
))

# Built-in QGIS main-window toolbars. Their own commands are core features, so
# they contribute only actions that a loaded Python plugin demonstrably owns.
CORE_TOOLBAR_OBJECT_NAMES = frozenset((
    "mAdvancedDigitizeToolBar",
    "mAnnotationsToolBar",
    "mAttributesToolBar",
    "mDataSourceManagerToolBar",
    "mDigitizeToolBar",
    "mFileToolBar",
    "mGpsToolBar",
    "mHelpToolBar",
    "mLabelToolBar",
    "mLayerToolBar",
    "mManageLayersToolBar",
    "mMapNavToolBar",
    "mMeshToolBar",
    "mSelectionToolBar",
    "mShapeDigitizeToolBar",
    "mSnappingToolBar",
))

# Built-in toolbars that exist for plugins (iface.addToolBarIcon,
# addRasterToolBarIcon, ...). Non-core actions on them are indexed.
PLUGIN_EXTENSION_TOOLBAR_OBJECT_NAMES = frozenset((
    "mDatabaseToolBar",
    "mPluginToolBar",
    "mPluginsToolBar",
    "mRasterToolBar",
    "mVectorToolBar",
    "mWebToolBar",
))

STANDARD_TOOLBAR_OBJECT_NAMES = (
    CORE_TOOLBAR_OBJECT_NAMES | PLUGIN_EXTENSION_TOOLBAR_OBJECT_NAMES)

# QGIS names its own QActions "mAction..."; plugins practically never do.
CORE_ACTION_OBJECT_NAME_PREFIX = "mAction"


def _safe_value(obj, method_name, default=None):
    try:
        method = getattr(obj, method_name)
        return method()
    except Exception:
        return default


def _safe_bool(obj, method_name, default=False):
    try:
        return bool(getattr(obj, method_name)())
    except Exception:
        return bool(default)


def _safe_action_details(action):
    """Read one action independently so a malformed plugin cannot abort scan."""
    label = best_action_label(action)
    object_name = clean_display_text(_safe_value(action, "objectName", ""))
    tooltip = clean_display_text(
        _safe_value(action, "toolTip", ""), html_allowed=True)
    status_tip = clean_display_text(
        _safe_value(action, "statusTip", ""), html_allowed=True)
    shortcut_object = _safe_value(action, "shortcut")
    shortcut = clean_display_text(
        _safe_value(shortcut_object, "toString", "") if shortcut_object else "")
    return {
        "label": label,
        "object_name": object_name,
        "tooltip": tooltip,
        "status_tip": status_tip,
        "shortcut": shortcut,
        "checkable": _safe_bool(action, "isCheckable"),
        "enabled": _safe_bool(action, "isEnabled", True),
        "visible": _safe_bool(action, "isVisible", True),
        "icon": _safe_value(action, "icon"),
    }


class ActionRecord(object):
    """Final searchable record for one current QAction."""

    __slots__ = (
        "key", "action", "owner", "function_path", "display",
        "search_text", "object_name", "tooltip", "status_tip",
        "toolbar_source", "menu_source", "icon", "enabled", "visible",
        "checkable", "shortcut", "provenance", "owner_quality",
    )

    def __init__(self, key, candidate):
        self.key = key
        self.action = candidate.action
        self.owner = candidate.owner
        self.function_path = candidate.function_path
        self.display = candidate.display
        self.object_name = candidate.object_name
        self.tooltip = candidate.tooltip
        self.status_tip = candidate.status_tip
        self.toolbar_source = candidate.toolbar_source
        self.menu_source = candidate.menu_source
        self.icon = candidate.icon
        self.enabled = candidate.enabled
        self.visible = candidate.visible
        self.checkable = candidate.checkable
        self.shortcut = candidate.shortcut
        self.provenance = tuple(sorted(candidate.provenance))
        self.owner_quality = candidate.owner_quality
        self.search_text = normalize_text(" ".join((
            self.owner,
            self.function_path,
            self.display,
            self.object_name,
            self.tooltip,
            self.status_tip,
            self.toolbar_source,
            self.menu_source,
        )))


class PluginActionCatalog(object):
    """Discover, deduplicate, cache, and resolve exposed plugin actions."""

    def __init__(self, iface, cache_lifetime=DEFAULT_CACHE_LIFETIME_SECONDS):
        self.iface = iface
        self.cache_lifetime = float(cache_lifetime)
        self.records = ()
        self._actions_by_key = {}
        self.last_refresh_time = 0.0
        self.statistics = {}

    def clear(self):
        """Drop all QAction references and immutable search data."""
        self.records = ()
        self._actions_by_key = {}
        self.last_refresh_time = 0.0
        self.statistics = {}
        self.iface = None

    def is_stale(self):
        return (
            self.last_refresh_time <= 0.0
            or time.monotonic() - self.last_refresh_time >= self.cache_lifetime
        )

    def ensure_fresh(self):
        if self.is_stale():
            self.refresh()
        return self.records

    def resolve(self, key):
        """Resolve an opaque result key only against the current snapshot."""
        action = self._actions_by_key.get(str(key))
        if not is_action(action) or not action_is_attached(action):
            return None
        return action

    def refresh(self):
        """Rebuild the complete GUI snapshot; call only on the GUI thread."""
        if self.iface is None:
            return self.records
        started = time.monotonic()
        candidates = []
        core_identities = self._collect_core_action_identities()
        ownership = self._collect_python_plugin_ownership()

        try:
            plugin_menu = self.iface.pluginMenu()
        except Exception as error:
            plugin_menu = None
            log_message("Could not access Plugins menu: %s" % error, "Warning")
        if plugin_menu is not None:
            self._walk_plugin_menu(
                plugin_menu, [], candidates, core_identities, ownership)

        self._scan_toolbars(
            candidates, core_identities, ownership)

        deduplicated = deduplicate_candidates(candidates)
        records = []
        actions_by_key = {}
        candidates_by_base_key = {}
        for candidate in deduplicated:
            if not is_action(candidate.action):
                continue
            base_key = stable_action_key(candidate)
            candidates_by_base_key.setdefault(base_key, []).append(candidate)

        for base_key, key_candidates in candidates_by_base_key.items():
            ambiguous = len(key_candidates) > 1
            for candidate in key_candidates:
                # Semantically indistinguishable commands get a per-live-
                # object suffix. This remains stable across cached refreshes
                # while ensuring a stale ambiguous key fails after reload
                # instead of triggering a different command.
                key = (
                    "%s:runtime-%x" % (
                        base_key, object_identity(candidate.action))
                    if ambiguous else base_key
                )
                record = ActionRecord(key, candidate)
                records.append(record)
                actions_by_key[key] = candidate.action

        records.sort(key=lambda record: (
            normalize_text(record.owner),
            normalize_text(record.function_path),
            record.key,
        ))
        # Replace both structures together and release every obsolete action.
        self.records = tuple(records)
        self._actions_by_key = actions_by_key
        self.last_refresh_time = time.monotonic()
        self.statistics = {
            "core_actions": len(core_identities),
            "discoveries": len(candidates),
            "records": len(records),
            "refresh_milliseconds": int(
                (self.last_refresh_time - started) * 1000),
        }
        return self.records

    def _collect_core_action_identities(self):
        identities = set()
        iface = self.iface
        try:
            names = dir(iface)
        except Exception as error:
            log_message("Could not inspect QGIS interface actions: %s" % error,
                        "Warning")
            return identities
        for name in names:
            if not name.startswith("action"):
                continue
            try:
                accessor = getattr(iface, name)
                if not callable(accessor):
                    continue
                action = accessor()
                if is_action(action):
                    identities.add(object_identity(action))
            except Exception:
                continue
        return identities

    def _is_excluded_action(self, action, core_identities, ownership=None):
        if not is_action(action):
            return True
        identity = object_identity(action)
        if identity in core_identities:
            return True
        object_name = clean_display_text(_safe_value(action, "objectName", ""))
        if object_name in CORE_ACTION_OBJECT_NAME_DENYLIST:
            return True
        if (object_name.startswith(CORE_ACTION_OBJECT_NAME_PREFIX)
                and not (ownership and identity in ownership)):
            return True
        if object_name.startswith(SELF_OBJECT_NAME_PREFIX):
            return True
        if _safe_bool(action, "isSeparator"):
            return True
        if EXCLUDE_HIDDEN_ACTIONS and not _safe_bool(
                action, "isVisible", True):
            return True
        try:
            if isinstance(action, QWidgetAction):
                return True
        except Exception:
            pass
        return False

    def _walk_plugin_menu(
            self, menu, path, candidates, core_identities, ownership):
        try:
            actions = tuple(menu.actions())
        except Exception as error:
            log_message("Could not inspect a Plugins submenu: %s" % error,
                        "Warning")
            return
        for action in actions:
            try:
                if self._is_excluded_action(
                        action, core_identities, ownership):
                    continue
                label = best_action_label(action)
                submenu = action_menu(action)
                if submenu is not None:
                    if label:
                        self._walk_plugin_menu(
                            submenu, path + [label], candidates,
                            core_identities, ownership)
                    continue
                if not label:
                    continue
                complete_path = path + [label]
                mapped_owner = ownership.get(object_identity(action))
                if len(complete_path) >= 2:
                    owner = complete_path[0]
                    owner_quality = 50
                    package_id = ""
                else:
                    owner = "Plugins"
                    owner_quality = 40
                    package_id = ""
                if mapped_owner and mapped_owner[1] > owner_quality:
                    owner, owner_quality, package_id = mapped_owner
                function_path = (
                    " > ".join(complete_path[1:])
                    if len(complete_path) >= 2 else label
                )
                details = _safe_action_details(action)
                candidates.append(ActionCandidate(
                    action=action,
                    owner=owner or package_id or "Plugins",
                    function_path=function_path,
                    menu_source=" > ".join(complete_path),
                    provenance=("plugins-menu",),
                    owner_quality=owner_quality,
                    **details
                ))
            except Exception as error:
                log_message("Skipped malformed Plugins-menu action: %s" % error,
                            "Warning")

    def _toolbar_owner(self, toolbar):
        title = clean_display_text(_safe_value(toolbar, "windowTitle", ""))
        object_name = clean_display_text(
            _safe_value(toolbar, "objectName", ""))
        readable_name = readable_object_name(object_name)
        if title:
            quality = 25 if object_name in STANDARD_TOOLBAR_OBJECT_NAMES else 30
            return title, quality
        if readable_name:
            return readable_name, 20
        return "Plugin", 0

    def _scan_toolbars(self, candidates, core_identities, ownership):
        toolbars = []
        seen = set()
        main_window = None
        try:
            main_window = self.iface.mainWindow()
            found = tuple(
                toolbar for toolbar in main_window.findChildren(QToolBar)
                # Toolbars embedded in dock panels (Layers, Browser, Styling,
                # loggers, ...) are widget-local tools, not plugin commands.
                if _safe_value(toolbar, "parentWidget") is main_window
            )
        except Exception as error:
            found = ()
            log_message("Could not enumerate QGIS toolbars: %s" % error,
                        "Warning")
        try:
            plugin_toolbar = self.iface.pluginToolBar()
            if plugin_toolbar is not None:
                found = tuple(found) + (plugin_toolbar,)
        except Exception:
            pass

        for toolbar in found:
            if toolbar is None or is_deleted(toolbar) or id(toolbar) in seen:
                continue
            seen.add(id(toolbar))
            toolbars.append(toolbar)

        for toolbar in toolbars:
            toolbar_object_name = clean_display_text(
                _safe_value(toolbar, "objectName", ""))
            owned_only = toolbar_object_name in CORE_TOOLBAR_OBJECT_NAMES
            owner_fallback, fallback_quality = self._toolbar_owner(toolbar)
            toolbar_source = clean_display_text(
                _safe_value(toolbar, "windowTitle", "")) or owner_fallback
            try:
                actions = tuple(toolbar.actions())
            except Exception as error:
                log_message("Could not inspect toolbar '%s': %s" % (
                    toolbar_source, error), "Warning")
                continue
            for action in actions:
                try:
                    if self._is_excluded_action(
                            action, core_identities, ownership):
                        continue
                    if owned_only and object_identity(action) not in ownership:
                        continue
                    # An action whose sole purpose is opening a menu is not a
                    # triggerable command for locator purposes.
                    if action_menu(action) is not None:
                        continue
                    details = _safe_action_details(action)
                    if not details["label"]:
                        continue
                    mapped_owner = ownership.get(object_identity(action))
                    if mapped_owner and (
                            owned_only or mapped_owner[1] > fallback_quality):
                        owner, owner_quality, package_id = mapped_owner
                    else:
                        owner = owner_fallback
                        owner_quality = fallback_quality
                        package_id = ""
                    candidates.append(ActionCandidate(
                        action=action,
                        owner=owner or package_id or "Plugin",
                        function_path=details["label"],
                        toolbar_source=toolbar_source,
                        provenance=("toolbar",),
                        owner_quality=owner_quality,
                        **details
                    ))
                except Exception as error:
                    log_message("Skipped malformed toolbar action: %s" % error,
                                "Warning")

    def _collect_python_plugin_ownership(self):
        """Build action-id ownership hints without depending on plugin internals."""
        ownership = {}
        try:
            import qgis.utils as qgis_utils
            plugins = getattr(qgis_utils, "plugins", {})
            metadata_reader = getattr(qgis_utils, "pluginMetadata", None)
        except Exception:
            return ownership

        try:
            plugin_items = tuple(plugins.items())
        except Exception:
            return ownership

        for package_id, plugin_instance in plugin_items:
            # Never inspect our own catalogue/filter objects. After the first
            # refresh they intentionally contain references to every indexed
            # action, which would otherwise make this plugin appear to own
            # every command on the next refresh.
            if is_self_plugin_package(package_id, __package__):
                continue
            display_name = ""
            if callable(metadata_reader):
                try:
                    display_name = clean_display_text(
                        metadata_reader(package_id, "name"))
                except Exception:
                    display_name = ""
            metadata_available = normalize_text(display_name) not in (
                "", "__error__", "null")
            if not metadata_available:
                display_name = readable_object_name(package_id) or package_id
            owner_quality = 60 if metadata_available else 10
            try:
                action_ids = self._bounded_plugin_action_ids(
                    plugin_instance, str(package_id))
                for action_id in action_ids:
                    ownership[action_id] = (
                        display_name, owner_quality, str(package_id))
            except Exception as error:
                log_message(
                    "Optional ownership inspection failed for '%s': %s" % (
                        package_id, error),
                    "Warning")
        return ownership

    def _bounded_plugin_action_ids(self, plugin_instance, package_id):
        found = set()
        visited = set()
        queue = [(plugin_instance, 0)]
        examined = 0
        package_prefix = package_id + "."

        while queue and examined < MAX_PLUGIN_OBJECTS_EXAMINED:
            value, depth = queue.pop(0)
            value_id = id(value)
            if value_id in visited:
                continue
            visited.add(value_id)
            examined += 1

            if is_action(value):
                found.add(object_identity(value))
                continue
            if depth >= MAX_PLUGIN_OBJECT_DEPTH or value is None:
                continue

            children = []
            if isinstance(value, dict):
                try:
                    children = list(value.values())[:MAX_CONTAINER_ITEMS]
                except Exception:
                    children = []
            elif isinstance(value, (list, tuple, set, frozenset)):
                try:
                    children = list(value)[:MAX_CONTAINER_ITEMS]
                except Exception:
                    children = []
            else:
                try:
                    if isinstance(value, (QMenu, QToolBar)):
                        children = list(value.actions())[:MAX_CONTAINER_ITEMS]
                    else:
                        module_name = getattr(
                            value.__class__, "__module__", "")
                        is_plugin_object = (
                            module_name == package_id
                            or module_name.startswith(package_prefix)
                            or value is plugin_instance
                        )
                        if is_plugin_object:
                            attributes = getattr(value, "__dict__", {})
                            children = list(attributes.values())[
                                :MAX_CONTAINER_ITEMS]
                except Exception:
                    children = []
            for child in children:
                queue.append((child, depth + 1))
        return found
