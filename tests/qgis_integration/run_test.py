"""In-QGIS integration test. Launched by run_qgis.ps1 via ``qgis --code``.

Writes a JSON report to $PAL_OUT and exits QGIS.
"""
import json, os, sys, traceback
from qgis.PyQt.QtCore import QTimer
from qgis.core import QgsLocatorContext, QgsFeedback, QgsLocator, QgsApplication, Qgis
import qgis.utils as U

OUT = os.environ["PAL_OUT"]
report = {"qgis": Qgis.QGIS_VERSION if hasattr(Qgis, "QGIS_VERSION") else Qgis.version(), "checks": {}, "errors": [], "log": []}

def onlog(msg, tag, level):
    if tag in ("PluginActionLocator", "Python warning", "Python error"):
        report["log"].append("%s: %s" % (tag, msg))
QgsApplication.messageLog().messageReceived.connect(onlog)

def check(name, cond, detail=""):
    report["checks"][name] = {"ok": bool(cond), "detail": str(detail)[:2000]}

def fetch(flt, text):
    res = []
    flt.resultFetched.connect(res.append)
    try:
        flt.fetchResults(text, QgsLocatorContext(), QgsFeedback())
    finally:
        flt.resultFetched.disconnect(res.append)
    return res

def main():
    try:
        iface = U.iface
        check("load_dummy", U.loadPlugin("pal_dummy") and U.startPlugin("pal_dummy"))
        check("load_pal", U.loadPlugin("plugin_action_locator") and U.startPlugin("plugin_action_locator"))
        plugin = U.plugins["plugin_action_locator"]
        dummy = U.plugins["pal_dummy"]
        check("two_filters", len(plugin._registered_filters) == 2, [f.prefix() for f in plugin._registered_filters])
        flt = plugin.filters[0]
        allres = fetch(flt, "")
        names = sorted(r.displayString for r in allres)
        check("all_results", allres, names)
        buf = fetch(flt, "ring buf")
        check("token_search", buf and buf[0].displayString == "PAL Dummy Tools - Multiple Ring Buffer", [r.displayString for r in buf])
        check("menu_toolbar_dedup", sum(1 for n in names if "Multiple Ring Buffer" in n) == 1)
        nested = fetch(flt, "shortest")
        check("nested_path", nested and nested[0].displayString == "PAL Dummy Tools - Analysis > Shortest Path", [r.displayString for r in nested])
        tb = fetch(flt, "toolbar only")
        check("toolbar_only", tb, [(r.displayString, r.description) for r in tb])
        check("no_core_actions", not any(("Python Console" in n or "Manage and Install" in n) for n in names))
        foreign = [n for n in names if not n.startswith("PAL Dummy Tools")]
        check("no_core_toolbar_noise", len(foreign) <= 6, foreign)
        check("vector_toolbar_action", any("Vector Gadget" in n for n in names))
        check("core_toolbar_plugin_action", "PAL Dummy Tools - Attribute Helper" in names, [n for n in names if "Attribute" in n])
        # trigger via filter
        flt.triggerResult(buf[0]); flt.triggerResult(nested[0])
        if tb: flt.triggerResult(tb[0])
        dis = fetch(flt, "disabled thing")
        check("disabled_described", dis and "unavailable" in dis[0].description.lower(), [r.description for r in dis])
        if dis: flt.triggerResult(dis[0])
        check("triggered", dummy.hits[:3] == ["buffer", "nested", "tbonly"] and "disabled" not in dummy.hits, dummy.hits)
        # through a real QgsLocator (exercise registry and thread/flag path)
        loc = QgsLocator()
        got = []
        loc.foundResult.connect(got.append)
        loc.registerFilter(flt.clone())
        loc.fetchResults("plug ring", QgsLocatorContext())
        from qgis.PyQt.QtCore import QCoreApplication, QElapsedTimer
        t = QElapsedTimer(); t.start()
        while loc.isRunning() and t.elapsed() < 5000:
            QCoreApplication.processEvents()
        QCoreApplication.processEvents()
        check("qgslocator_prefix", got and "Multiple Ring Buffer" in got[0].displayString, [r.displayString for r in got])
        if got:
            got[0].filter.triggerResult(got[0])
        check("qgslocator_trigger", dummy.hits.count("buffer") == 2, dummy.hits)
        # stale after dummy unload
        U.unloadPlugin("pal_dummy")
        for _ in range(5):
            QCoreApplication.processEvents()
        before = len(dummy.hits)
        flt.triggerResult(buf[0])
        check("stale_not_triggered", len(dummy.hits) == before, dummy.hits)
        import time; time.sleep(1.0)
        after = fetch(flt, "ring buf")
        check("stale_removed", not after, [r.displayString for r in after])
        check("unload_pal", U.unloadPlugin("plugin_action_locator"))
        check("reload_pal", U.loadPlugin("plugin_action_locator") and U.startPlugin("plugin_action_locator"))
        check("unload_pal2", U.unloadPlugin("plugin_action_locator"))
        report["all_names_sample"] = names
    except Exception:
        report["errors"].append(traceback.format_exc())
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=1, ensure_ascii=False)
    os._exit(0)

QTimer.singleShot(3000, main)

