# -*- coding: utf-8 -*-
"""QGIS entry point for Plugin Action Locator."""


def classFactory(iface):
    """Create the plugin instance expected by the QGIS plugin loader."""
    from .plugin_action_locator import PluginActionLocatorPlugin

    return PluginActionLocatorPlugin(iface)
