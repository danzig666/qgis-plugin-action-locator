# -*- coding: utf-8 -*-
"""Compatibility helpers for QGIS 3/4, Qt 5/6, and SIP variants."""

from __future__ import unicode_literals

try:
    from qgis.PyQt.QtGui import QAction
except ImportError:
    from qgis.PyQt.QtWidgets import QAction

from qgis.PyQt.QtWidgets import QMenu, QToolBar, QWidgetAction
from qgis.core import Qgis, QgsLocatorFilter, QgsMessageLog

try:
    from qgis.PyQt import sip
except ImportError:
    import sip


LOG_TAG = "PluginActionLocator"


def locator_priority_high():
    """Return the scoped or legacy locator high-priority value."""
    try:
        return QgsLocatorFilter.Priority.High
    except AttributeError:
        return QgsLocatorFilter.High


def locator_fast_flag():
    """Return FlagFast from scoped QGIS 4 or legacy QGIS 3 enums."""
    try:
        return QgsLocatorFilter.Flag.FlagFast
    except AttributeError:
        return QgsLocatorFilter.FlagFast


def message_level(name):
    """Resolve Qgis message-level enum values across QGIS generations."""
    try:
        return getattr(Qgis.MessageLevel, name)
    except AttributeError:
        return getattr(Qgis, name)


def log_message(message, level_name="Info"):
    """Log without allowing a logging compatibility issue to escape."""
    try:
        QgsMessageLog.logMessage(
            str(message), LOG_TAG, level=message_level(level_name))
    except Exception:
        # Logging must never destabilize locator execution.
        pass


def is_deleted(qt_object):
    """Return True for a missing wrapper or deleted underlying C++ object."""
    if qt_object is None:
        return True
    try:
        return bool(sip.isdeleted(qt_object))
    except (AttributeError, TypeError):
        return False
    except Exception:
        return True


def object_identity(qt_object):
    """Return a stable identity for the underlying C++ object.

    ``id()`` of a SIP wrapper is not stable: wrappers for C++-owned objects
    may be garbage collected and recreated, and a freed ``id`` can be reused
    by an unrelated wrapper. The C++ address is stable for the object's life.
    """
    try:
        return int(sip.unwrapinstance(qt_object))
    except Exception:
        return id(qt_object)


def set_result_user_data(result, value):
    """Store userData on a QgsLocatorResult (method in QGIS >= 3.18)."""
    setter = getattr(result, "setUserData", None)
    if callable(setter):
        setter(value)
    else:
        result.userData = value


def result_user_data(result):
    """Read userData from a QgsLocatorResult across QGIS versions."""
    value = getattr(result, "userData", None)
    if callable(value):
        value = value()
    return value


def action_menu(action):
    """Return the QMenu attached to an action, or None (Qt 5 and Qt 6)."""
    try:
        menu = action.menu()
        if menu is not None:
            return menu
    except Exception:
        pass
    menu_in_action = getattr(QMenu, "menuInAction", None)
    if callable(menu_in_action):
        try:
            return menu_in_action(action)
        except Exception:
            pass
    return None


def action_is_attached(action):
    """Return True while an action is still shown by some menu or toolbar.

    A plugin that unloads removes its actions from menus/toolbars but the
    QAction itself may survive (e.g. parented to the main window), so a cached
    locator result must not trigger it any more.
    """
    for accessor in ("associatedObjects", "associatedWidgets"):
        method = getattr(action, accessor, None)
        if callable(method):
            try:
                return len(method()) > 0
            except Exception:
                continue
    return True


def is_action(value):
    """Safely test whether value is a live QAction."""
    if value is None or is_deleted(value):
        return False
    try:
        return isinstance(value, QAction)
    except Exception:
        return False
