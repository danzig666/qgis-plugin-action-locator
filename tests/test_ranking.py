# -*- coding: utf-8 -*-

import unittest

from plugin_action_locator.ranking import rank_record, sort_matches
from plugin_action_locator.tests.helpers import SearchRecord


class RankingTest(unittest.TestCase):

    def test_exact_function_out_ranks_tooltip_only(self):
        exact = SearchRecord(key="exact", function_path="Buffer")
        tooltip = SearchRecord(
            key="tooltip", function_path="Run tool", tooltip="Buffer")
        self.assertGreater(
            rank_record(exact, "buffer"),
            rank_record(tooltip, "buffer"),
        )

    def test_enabled_slightly_out_ranks_disabled(self):
        enabled = SearchRecord(key="enabled", function_path="Buffer")
        disabled = SearchRecord(
            key="disabled", function_path="Buffer", enabled=False)
        self.assertGreater(
            rank_record(enabled, "buffer"),
            rank_record(disabled, "buffer"),
        )

    def test_function_match_out_ranks_plugin_only_match(self):
        function = SearchRecord(
            key="function", owner="Tools", function_path="Buffer")
        plugin = SearchRecord(
            key="plugin", owner="Buffer", function_path="Run")
        self.assertGreater(
            rank_record(function, "buffer"),
            rank_record(plugin, "buffer"),
        )

    def test_alphabetical_tie_break_is_deterministic(self):
        records = [
            SearchRecord(key="z", owner="Zulu", function_path="Buffer"),
            SearchRecord(key="a", owner="Alpha", function_path="Buffer"),
        ]
        ordered = [record.owner for score, record in sort_matches(
            records, "buffer")]
        self.assertEqual(["Alpha", "Zulu"], ordered)


if __name__ == "__main__":
    unittest.main()
