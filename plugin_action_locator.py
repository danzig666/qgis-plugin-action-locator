# -*- coding: utf-8 -*-
"""Main QGIS plugin lifecycle."""

from __future__ import unicode_literals

from .action_catalog import PluginActionCatalog
from .compatibility import log_message
from .locator_filter import PluginActionLocatorFilter


class PluginActionLocatorPlugin(object):
    """Register two prefix aliases over one shared action catalogue."""

    FILTER_SPECS = (
        ("plug", "PluginActionLocatorPlug"),
        ("plg", "PluginActionLocatorPlg"),
    )

    def __init__(self, iface):
        self.iface = iface
        self.catalog = PluginActionCatalog(iface)
        self.filters = []
        self._registered_filters = []

    def initGui(self):
        if self._registered_filters:
            log_message(
                "Locator filters are already registered; duplicate initGui "
                "call ignored.",
                "Warning")
            return
        try:
            self.catalog.refresh()
        except Exception as error:
            log_message("Initial action catalogue refresh failed: %s" % error,
                        "Warning")

        for prefix_value, filter_name in self.FILTER_SPECS:
            locator_filter = PluginActionLocatorFilter(
                self.iface,
                self.catalog,
                prefix_value,
                filter_name,
            )
            self.filters.append(locator_filter)
            try:
                self._register_filter(locator_filter)
                self._registered_filters.append(locator_filter)
            except Exception as error:
                log_message(
                    "Could not register Locator filter '%s': %s" % (
                        filter_name, error),
                    "Critical")

    def unload(self):
        # Work from a copy so every filter gets a cleanup attempt even if one
        # third-party or QGIS registry call fails.
        for locator_filter in tuple(self._registered_filters):
            try:
                filter_name = locator_filter.name()
            except Exception:
                filter_name = "unknown"
            try:
                self._deregister_filter(locator_filter)
            except Exception as error:
                log_message(
                    "Could not deregister Locator filter '%s': %s" % (
                        filter_name, error),
                    "Critical")
        self._registered_filters = []
        self.filters = []
        if self.catalog is not None:
            self.catalog.clear()
        self.catalog = None
        self.iface = None

    def _register_filter(self, locator_filter):
        self.iface.registerLocatorFilter(locator_filter)

    def _deregister_filter(self, locator_filter):
        self.iface.deregisterLocatorFilter(locator_filter)
