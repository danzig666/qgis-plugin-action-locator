# -*- coding: utf-8 -*-
"""Small records used by tests without importing QGIS."""


class SearchRecord(object):
    def __init__(
            self, key="key", owner="Example Plugin",
            function_path="Example Function", object_name="", tooltip="",
            status_tip="", toolbar_source="", menu_source="", enabled=True,
            visible=True, owner_quality=50):
        self.key = key
        self.owner = owner
        self.function_path = function_path
        self.display = "%s - %s" % (owner, function_path)
        self.object_name = object_name
        self.tooltip = tooltip
        self.status_tip = status_tip
        self.toolbar_source = toolbar_source
        self.menu_source = menu_source
        self.enabled = enabled
        self.visible = visible
        self.owner_quality = owner_quality
