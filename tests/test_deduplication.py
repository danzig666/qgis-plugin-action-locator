# -*- coding: utf-8 -*-

import unittest

from plugin_action_locator.catalog_logic import (
    ActionCandidate,
    deduplicate_candidates,
    is_self_plugin_package,
)


class FakeAction(object):
    pass


def candidate(
        action, owner="Example Plugin", path="Export", object_name="",
        menu="", toolbar="", owner_quality=50, tooltip=""):
    return ActionCandidate(
        action=action,
        owner=owner,
        function_path=path,
        label=path,
        object_name=object_name,
        menu_source=menu,
        toolbar_source=toolbar,
        owner_quality=owner_quality,
        tooltip=tooltip,
        provenance=("test",),
    )


class DeduplicationTest(unittest.TestCase):

    def test_locator_package_is_excluded_from_ownership_inference(self):
        self.assertTrue(is_self_plugin_package(
            "plugin_action_locator",
            "plugin_action_locator.action_catalog",
        ))
        self.assertFalse(is_self_plugin_package(
            "third_party_plugin",
            "plugin_action_locator.action_catalog",
        ))

    def test_same_action_object_in_menu_and_toolbar(self):
        action = FakeAction()
        records = deduplicate_candidates([
            candidate(action, menu="Example Plugin > Export"),
            candidate(action, toolbar="Plugins"),
        ])
        self.assertEqual(1, len(records))
        self.assertTrue(records[0].menu_source)
        self.assertTrue(records[0].toolbar_source)

    def test_two_objects_with_same_owner_and_object_name(self):
        records = deduplicate_candidates([
            candidate(FakeAction(), object_name="example_export"),
            candidate(FakeAction(), object_name="example_export"),
        ])
        self.assertEqual(1, len(records))

    def test_different_object_names_with_identical_labels(self):
        records = deduplicate_candidates([
            candidate(FakeAction(), object_name="export_a"),
            candidate(FakeAction(), object_name="export_b"),
        ])
        self.assertEqual(2, len(records))

    def test_same_generic_label_under_different_plugins(self):
        records = deduplicate_candidates([
            candidate(FakeAction(), owner="Plugin A", path="Settings"),
            candidate(FakeAction(), owner="Plugin B", path="Settings"),
        ])
        self.assertEqual(2, len(records))

    def test_same_generic_label_in_one_plugin_is_not_collapsed(self):
        records = deduplicate_candidates([
            candidate(FakeAction(), path="Settings"),
            candidate(FakeAction(), path="Settings"),
        ])
        self.assertEqual(2, len(records))

    def test_menu_path_preferred_over_toolbar_label(self):
        action = FakeAction()
        records = deduplicate_candidates([
            candidate(
                action, path="Export selected", toolbar="Example Toolbar",
                tooltip="Export selected"),
            candidate(
                action, path="Export > Export selected features",
                menu="Example Plugin > Export > Export selected features"),
        ])
        self.assertEqual(
            "Export > Export selected features", records[0].function_path)

    def test_enabled_duplicate_is_the_one_triggered(self):
        disabled, enabled = FakeAction(), FakeAction()
        first = candidate(disabled, menu="Example Plugin > Export")
        first.enabled = False
        records = deduplicate_candidates([
            first, candidate(enabled, toolbar="Example Toolbar")])
        self.assertEqual(1, len(records))
        self.assertTrue(records[0].enabled)
        self.assertIs(enabled, records[0].action)

    def test_metadata_owner_preferred_over_toolbar_title(self):
        action = FakeAction()
        records = deduplicate_candidates([
            candidate(
                action, owner="Raster", toolbar="Raster", owner_quality=25),
            candidate(
                action, owner="Real Plugin Name", owner_quality=60),
        ])
        self.assertEqual("Real Plugin Name", records[0].owner)


if __name__ == "__main__":
    unittest.main()
