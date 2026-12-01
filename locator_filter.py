# -*- coding: utf-8 -*-
"""QGIS Locator filter backed by a shared PluginActionCatalog."""

from __future__ import unicode_literals

from qgis.core import QgsLocatorFilter, QgsLocatorResult

from .compatibility import (
    is_action,
    result_user_data,
    set_result_user_data,
    is_deleted,
    locator_fast_flag,
    locator_priority_high,
    log_message,
)
from .ranking import sort_matches


MAX_RESULTS = 250


class PluginActionLocatorFilter(QgsLocatorFilter):
    """Search cached action metadata and trigger the original QAction."""

    def __init__(self, iface, catalog, prefix_value, filter_name):
        QgsLocatorFilter.__init__(self)
        self.iface = iface
        self.catalog = catalog
        self.prefix_value = prefix_value
        self.filter_name = filter_name
        self.setUseWithoutPrefix(False)

    def name(self):
        return self.filter_name

    def clone(self):
        return PluginActionLocatorFilter(
            self.iface,
            self.catalog,
            self.prefix_value,
            self.filter_name,
        )

    def displayName(self):
        return self.tr("Plugin actions")

    def prefix(self):
        return self.prefix_value

    def priority(self):
        return locator_priority_high()

    def flags(self):
        # FlagFast ensures this lightweight GUI snapshot refresh runs on the
        # main thread instead of touching Qt widgets from a worker.
        return locator_fast_flag()

    def fetchResults(self, search, context, feedback):
        try:
            records = self.catalog.ensure_fresh()
        except Exception as error:
            log_message("Catalogue refresh during search failed: %s" % error,
                        "Critical")
            return

        try:
            matches = sort_matches(records, search)
        except Exception as error:
            log_message("Action search failed: %s" % error, "Critical")
            return

        emitted = 0
        for score, record in matches:
            try:
                if feedback is not None and feedback.isCanceled():
                    return
            except Exception:
                pass
            if emitted >= MAX_RESULTS:
                return

            try:
                result = QgsLocatorResult()
                result.filter = self
                result.displayString = record.display
                result.description = self._description(record)
                set_result_user_data(result, record.key)
                result.icon = record.icon
                result.score = score
                if hasattr(result, "group"):
                    result.group = self.displayName()
                self.resultFetched.emit(result)
                emitted += 1
            except Exception as error:
                log_message("Could not construct locator result: %s" % error,
                            "Warning")

    def triggerResult(self, result):
        try:
            key = result_user_data(result)
            if key is None:
                raise ValueError("missing userData")
            key = str(key)
        except Exception:
            self._warn(self.tr("The selected plugin action is unavailable."))
            return

        action = self.catalog.resolve(key)
        if action is None:
            try:
                self.catalog.refresh()
                action = self.catalog.resolve(key)
            except Exception as error:
                log_message("Refresh while resolving an action failed: %s" %
                            error, "Warning")

        if not is_action(action) or is_deleted(action):
            log_message("Locator result refers to a deleted or stale QAction.",
                        "Warning")
            self._warn(self.tr(
                "This plugin action is no longer available. "
                "Try searching again."))
            return

        try:
            if not action.isVisible():
                self._warn(self.tr("This plugin action is currently hidden."))
                return
            if not action.isEnabled():
                self._warn(self.tr(
                    "This plugin action is currently unavailable."))
                return
            action.trigger()
        except Exception as error:
            log_message("Failed to trigger plugin action: %s" % error,
                        "Critical")
            self._warn(self.tr("The plugin action could not be started."))

    def _description(self, record):
        contexts = []
        if record.menu_source:
            contexts.append(self.tr("Plugins menu: %s") % record.menu_source)
        if record.toolbar_source:
            contexts.append(self.tr("Toolbar: %s") % record.toolbar_source)
        if record.shortcut:
            contexts.append(self.tr("Shortcut: %s") % record.shortcut)
        description = " · ".join(contexts)
        if not record.enabled:
            unavailable = self.tr("Currently unavailable")
            return (
                "%s · %s" % (unavailable, description)
                if description else unavailable
            )
        return description

    def _warn(self, message):
        try:
            self.iface.messageBar().pushWarning(
                self.tr("Plugin Action Locator"), message)
        except Exception as error:
            log_message("Could not show warning '%s': %s" % (message, error),
                        "Warning")
