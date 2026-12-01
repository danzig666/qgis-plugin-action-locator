# -*- coding: utf-8 -*-

import unittest

from plugin_action_locator.text_utils import (
    clean_display_text,
    normalize_text,
    remove_mnemonics,
    strip_html,
)


class TextUtilsTest(unittest.TestCase):

    def test_removes_mnemonic(self):
        self.assertEqual("Configure", clean_display_text("&Configure…"))

    def test_preserves_escaped_ampersand(self):
        self.assertEqual("Rock & Roll", remove_mnemonics("Rock && Roll"))

    def test_removes_ascii_ellipsis_and_shortcut(self):
        self.assertEqual(
            "Export", clean_display_text("Export...\tCtrl+E"))

    def test_removes_unicode_ellipsis(self):
        self.assertEqual("Configure", clean_display_text("Configure…"))

    def test_unicode_casefolding(self):
        self.assertEqual("strasse", normalize_text("Straße"))

    def test_repeated_whitespace(self):
        self.assertEqual("alpha beta", normalize_text(" Alpha \n\t beta "))

    def test_html_tooltip(self):
        self.assertEqual(
            "Export selected features",
            strip_html("<p><b>Export</b> selected<br>features</p>"),
        )


if __name__ == "__main__":
    unittest.main()
