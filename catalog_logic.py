# -*- coding: utf-8 -*-
"""Pure candidate merging and stable-key logic."""

from __future__ import unicode_literals

import hashlib

from .text_utils import normalize_text


GENERIC_LABELS = frozenset((
    "about", "configure", "configuration", "help", "options", "preferences",
    "settings",
))


def is_self_plugin_package(package_id, module_package):
    """Return True when a qgis.utils plugin entry is this plugin itself."""
    own_root = str(module_package or "").split(".", 1)[0]
    return (
        bool(own_root)
        and normalize_text(package_id) == normalize_text(own_root)
    )


class ActionCandidate(object):
    """Mutable discovery record which deliberately has no Qt dependency."""

    def __init__(
            self, action, owner, function_path, label="", object_name="",
            tooltip="", status_tip="", shortcut="", checkable=False,
            enabled=True, visible=True, toolbar_source="", menu_source="",
            icon=None, provenance=None, owner_quality=0):
        self.action = action
        self.owner = owner or "Plugin"
        self.function_path = function_path or label
        self.label = label or function_path
        self.object_name = object_name or ""
        self.tooltip = tooltip or ""
        self.status_tip = status_tip or ""
        self.shortcut = shortcut or ""
        self.checkable = bool(checkable)
        self.enabled = bool(enabled)
        self.visible = bool(visible)
        self.toolbar_source = toolbar_source or ""
        self.menu_source = menu_source or ""
        self.icon = icon
        self.provenance = set(provenance or ())
        self.owner_quality = int(owner_quality)

    @property
    def display(self):
        if normalize_text(self.owner) == normalize_text(self.function_path):
            return "Plugins - %s" % self.function_path
        return "%s - %s" % (self.owner, self.function_path)


def semantic_identity(candidate):
    """Return a conservative identity or None when merging is unsafe."""
    owner = normalize_text(candidate.owner)
    object_name = normalize_text(candidate.object_name)
    path = normalize_text(candidate.function_path)
    shortcut = normalize_text(candidate.shortcut)
    if not owner:
        return None
    if object_name:
        return ("object", owner, object_name)
    leaf = path.rsplit(">", 1)[-1].strip()
    if not path or leaf in GENERIC_LABELS:
        return None
    return ("path", owner, path, shortcut, bool(candidate.checkable))


def can_semantically_merge(first, second):
    """Apply object-name safeguards before comparing semantic identities."""
    first_object = normalize_text(first.object_name)
    second_object = normalize_text(second.object_name)
    if first_object and second_object and first_object != second_object:
        return False
    # A named and unnamed action are not merged: the missing name is too weak.
    if bool(first_object) != bool(second_object):
        return False
    first_identity = semantic_identity(first)
    return first_identity is not None and first_identity == semantic_identity(second)


def _has_icon(icon):
    if icon is None:
        return False
    try:
        return not icon.isNull()
    except Exception:
        return True


def merge_candidates(target, incoming):
    """Merge provenance and retain the strongest labels and metadata."""
    if incoming.owner_quality > target.owner_quality:
        target.owner = incoming.owner
        target.owner_quality = incoming.owner_quality

    # Menus preserve a useful nested path; toolbar labels are often abbreviated.
    incoming_has_menu = bool(incoming.menu_source)
    target_has_menu = bool(target.menu_source)
    if incoming_has_menu and (
            not target_has_menu
            or incoming.function_path.count(" > ") >
            target.function_path.count(" > ")):
        target.function_path = incoming.function_path
        target.label = incoming.label
    elif not target.function_path and incoming.function_path:
        target.function_path = incoming.function_path
        target.label = incoming.label

    for attribute in (
            "object_name", "tooltip", "status_tip", "shortcut",
            "toolbar_source", "menu_source"):
        if not getattr(target, attribute) and getattr(incoming, attribute):
            setattr(target, attribute, getattr(incoming, attribute))

    if not _has_icon(target.icon) and _has_icon(incoming.icon):
        target.icon = incoming.icon
    if incoming.enabled and not target.enabled:
        # Trigger the one that works, not the disabled duplicate.
        target.action = incoming.action
    target.enabled = target.enabled or incoming.enabled
    target.visible = target.visible or incoming.visible
    target.checkable = target.checkable or incoming.checkable
    target.provenance.update(incoming.provenance)
    return target


def deduplicate_candidates(candidates):
    """Merge discoveries first by QAction identity, then conservatively."""
    merged = []
    by_action_identity = {}
    semantic_buckets = {}

    for candidate in candidates:
        identity = id(candidate.action)
        existing = by_action_identity.get(identity)
        if existing is not None and existing.action is candidate.action:
            merge_candidates(existing, candidate)
            continue

        semantic = semantic_identity(candidate)
        semantic_existing = semantic_buckets.get(semantic)
        if (semantic is not None and semantic_existing is not None
                and can_semantically_merge(semantic_existing, candidate)):
            merge_candidates(semantic_existing, candidate)
            by_action_identity[identity] = semantic_existing
            continue

        merged.append(candidate)
        by_action_identity[identity] = candidate
        if semantic is not None:
            semantic_buckets[semantic] = candidate

    return merged


def stable_action_key(candidate):
    """Generate an opaque, deterministic locator userData key."""
    components = (
        normalize_text(candidate.owner),
        normalize_text(candidate.object_name),
        normalize_text(candidate.function_path),
        normalize_text(candidate.shortcut),
        "1" if candidate.checkable else "0",
    )
    digest = hashlib.sha1("\x1f".join(components).encode("utf-8")).hexdigest()
    return "pal:%s" % digest
