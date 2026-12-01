# -*- coding: utf-8 -*-
"""Pure text helpers shared by discovery, search, and unit tests."""

from __future__ import unicode_literals

import html
import re
import unicodedata
from html.parser import HTMLParser


_WHITESPACE_RE = re.compile(r"\s+", re.UNICODE)
_TRAILING_ELLIPSIS_RE = re.compile(r"(?:\.\.\.|…)\s*$", re.UNICODE)


class _PlainTextParser(HTMLParser):
    """Small, dependency-free HTML-to-text converter for Qt tooltips."""

    def __init__(self):
        HTMLParser.__init__(self)
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)

    def handle_starttag(self, tag, attrs):
        if tag.lower() in ("br", "p", "div", "li", "tr"):
            self.parts.append(" ")

    def handle_endtag(self, tag):
        if tag.lower() in ("p", "div", "li", "tr", "td"):
            self.parts.append(" ")

    def text(self):
        return " ".join(self.parts)


def collapse_whitespace(value):
    """Collapse all Unicode whitespace and strip the result."""
    if value is None:
        return ""
    return _WHITESPACE_RE.sub(" ", str(value)).strip()


def strip_html(value):
    """Convert a small or malformed HTML fragment to readable plain text."""
    if value is None:
        return ""
    source = str(value)
    if "<" not in source and "&" not in source:
        return collapse_whitespace(source)
    parser = _PlainTextParser()
    try:
        parser.feed(source)
        parser.close()
        result = parser.text()
    except Exception:
        result = re.sub(r"<[^>]*>", " ", source)
    return collapse_whitespace(html.unescape(result))


def remove_mnemonics(value):
    """Remove Qt mnemonic markers while retaining escaped ampersands."""
    if value is None:
        return ""
    text = str(value)
    output = []
    index = 0
    length = len(text)
    while index < length:
        character = text[index]
        if character == "&":
            if index + 1 < length and text[index + 1] == "&":
                output.append("&")
                index += 2
                continue
            index += 1
            continue
        output.append(character)
        index += 1
    return "".join(output)


def clean_display_text(value, html_allowed=False):
    """Return a concise label without changing the source QAction."""
    if value is None:
        return ""
    # Preserve the tab long enough to remove QAction shortcut suffixes.
    source = str(value).split("\t", 1)[0]
    text = strip_html(source) if html_allowed else source
    # QAction text may append a keyboard shortcut after a tab.
    text = remove_mnemonics(text)
    text = collapse_whitespace(text)
    text = _TRAILING_ELLIPSIS_RE.sub("", text)
    return collapse_whitespace(text)


def normalize_text(value):
    """Apply the Unicode-aware normalization used by every search field."""
    if value is None:
        return ""
    normalized = unicodedata.normalize("NFKC", str(value)).casefold()
    return collapse_whitespace(normalized)


def readable_object_name(value):
    """Turn a camelCase/underscore Qt object name into a fallback label."""
    text = collapse_whitespace(value)
    if not text:
        return ""
    text = re.sub(r"[_\-]+", " ", text)
    text = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", text)
    text = re.sub(r"^(?:mAction|action|mToolbar|toolbar)\s*", "", text,
                  flags=re.IGNORECASE)
    return collapse_whitespace(text)


def best_action_label(action):
    """Read the best available human-readable QAction label safely."""
    accessors = (
        ("text", False),
        ("iconText", False),
        ("toolTip", True),
        ("statusTip", True),
        ("objectName", False),
    )
    for accessor_name, html_allowed in accessors:
        try:
            accessor = getattr(action, accessor_name)
            value = accessor()
            cleaned = clean_display_text(value, html_allowed=html_allowed)
            if cleaned:
                if accessor_name == "objectName":
                    return readable_object_name(cleaned)
                return cleaned
        except Exception:
            continue
    return ""
