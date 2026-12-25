# -*- coding: utf-8 -*-

import unittest

from plugin_action_locator.ranking import query_matches
from plugin_action_locator.tests.helpers import SearchRecord


class SearchTest(unittest.TestCase):

    def test_lowercase_query_against_uppercase_action(self):
        record = SearchRecord(function_path="MULTIPLE RING BUFFER")
        self.assertTrue(query_matches(record, "buffer"))

    def test_uppercase_query_against_lowercase_action(self):
        record = SearchRecord(function_path="multiple ring buffer")
        self.assertTrue(query_matches(record, "BUFFER"))

    def test_middle_substring(self):
        record = SearchRecord(function_path="Configuration")
        self.assertTrue(query_matches(record, "fig"))

    def test_plugin_name_match(self):
        record = SearchRecord(
            owner="QuickMapServices", function_path="Search QMS")
        self.assertTrue(query_matches(record, "map"))

    def test_nested_menu_match(self):
        record = SearchRecord(
            function_path="Analysis > Network > Shortest Path")
        self.assertTrue(query_matches(record, "network"))

    def test_menu_title_different_from_plugin_name(self):
        record = SearchRecord(
            owner="Real Plugin Name", function_path="Export",
            menu_source="Menu Title > Export")
        self.assertTrue(query_matches(record, "menu title"))
        self.assertTrue(query_matches(record, "title export"))

    def test_multi_token_partial_match(self):
        record = SearchRecord(function_path="Multiple Ring Buffer")
        self.assertTrue(query_matches(record, "ring buf"))

    def test_token_order_is_independent(self):
        record = SearchRecord(function_path="Multiple Ring Buffer")
        self.assertTrue(query_matches(record, "buf multi"))

    def test_empty_query_matches(self):
        self.assertTrue(query_matches(SearchRecord(), ""))

    def test_accented_unicode_casefolding(self):
        record = SearchRecord(function_path="Árvíztűrő térkép")
        self.assertTrue(query_matches(record, "ÁRVÍZ"))


if __name__ == "__main__":
    unittest.main()
