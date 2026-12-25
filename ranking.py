# -*- coding: utf-8 -*-
"""Pure matching and deterministic scoring for locator records."""

from __future__ import unicode_literals

from .text_utils import normalize_text


def searchable_text(record):
    values = (
        record.owner,
        record.function_path,
        record.display,
        record.object_name,
        record.tooltip,
        record.status_tip,
        record.toolbar_source,
        record.menu_source,
    )
    return normalize_text(" ".join(value or "" for value in values))


def query_matches(record, query):
    """Match a contiguous query or every token, without token ordering."""
    normalized_query = normalize_text(query)
    if not normalized_query:
        return True
    combined = searchable_text(record)
    if normalized_query in combined:
        return True
    tokens = tuple(token for token in normalized_query.split(" ") if token)
    return bool(tokens) and all(token in combined for token in tokens)


def rank_record(record, query):
    """Return a stable score in the inclusive range 0.0..1.0."""
    normalized_query = normalize_text(query)
    function_name = normalize_text(record.function_path)
    owner = normalize_text(record.owner)
    display = normalize_text(record.display)
    primary = normalize_text(" ".join((record.owner, record.function_path)))
    secondary = normalize_text(" ".join((
        record.object_name, record.tooltip, record.status_tip,
        record.toolbar_source,
    )))

    if not normalized_query:
        base = 0.30
    elif function_name == normalized_query:
        base = 0.94
    elif function_name.startswith(normalized_query):
        base = 0.88
    elif owner == normalized_query:
        base = 0.84
    elif owner.startswith(normalized_query):
        base = 0.80
    elif display.startswith(normalized_query):
        base = 0.76
    elif normalized_query in function_name:
        base = 0.72
    elif normalized_query in owner:
        base = 0.68
    elif normalized_query in display:
        base = 0.64
    else:
        tokens = tuple(
            token for token in normalized_query.split(" ") if token)
        if tokens and all(token in primary for token in tokens):
            base = 0.60
        elif normalized_query in secondary or (
                tokens and all(token in secondary for token in tokens)):
            base = 0.48
        else:
            base = 0.40

    if record.enabled:
        base += 0.015
    if record.visible:
        base += 0.010
    if record.menu_source:
        base += 0.015
    if getattr(record, "owner_quality", 0) >= 40:
        base += 0.010
    return max(0.0, min(1.0, base))


def sort_matches(records, query):
    """Filter and sort using score, owner, then function path."""
    scored = [
        (rank_record(record, query), record)
        for record in records if query_matches(record, query)
    ]
    scored.sort(key=lambda item: (
        -item[0],
        normalize_text(item[1].owner),
        normalize_text(item[1].function_path),
        item[1].key,
    ))
    return scored
