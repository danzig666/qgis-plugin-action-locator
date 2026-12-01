try:
    from qgis.PyQt.QtGui import QAction
except ImportError:
    from qgis.PyQt.QtWidgets import QAction
from qgis.PyQt.QtWidgets import QMenu

class Dummy(object):
    def __init__(self, iface):
        self.iface = iface
        self.hits = []
    def initGui(self):
        mw = self.iface.mainWindow()
        self.a_buffer = QAction("Multiple Ring &Buffer...", mw)
        self.a_buffer.setObjectName("palDummyBuffer")
        self.a_buffer.triggered.connect(lambda: self.hits.append("buffer"))
        self.a_cfg = QAction("Settings", mw)
        self.a_cfg.triggered.connect(lambda: self.hits.append("settings"))
        self.a_disabled = QAction("Disabled Thing", mw)
        self.a_disabled.setEnabled(False)
        self.a_disabled.triggered.connect(lambda: self.hits.append("disabled"))
        self.iface.addPluginToMenu("PAL &Dummy Tools", self.a_buffer)
        self.iface.addPluginToMenu("PAL &Dummy Tools", self.a_cfg)
        self.iface.addPluginToMenu("PAL &Dummy Tools", self.a_disabled)
        self.sub = QMenu("Analysis", mw)
        self.a_nested = QAction("Shortest Path", mw)
        self.a_nested.triggered.connect(lambda: self.hits.append("nested"))
        self.sub.addAction(self.a_nested)
        self.iface.addPluginToMenu("PAL &Dummy Tools", self.sub.menuAction())
        self.iface.addToolBarIcon(self.a_buffer)
        self.tb = self.iface.addToolBar("PAL Dummy Toolbar")
        self.tb.setObjectName("palDummyToolbar")
        self.a_tbonly = QAction("Toolbar Only Command", mw)
        self.a_tbonly.triggered.connect(lambda: self.hits.append("tbonly"))
        self.tb.addAction(self.a_tbonly)
        self.a_vec = QAction("Vector Gadget", mw)
        self.a_vec.triggered.connect(lambda: self.hits.append("vec"))
        self.iface.addVectorToolBarIcon(self.a_vec)
        self.a_attr = QAction("Attribute Helper", mw)
        self.a_attr.triggered.connect(lambda: self.hits.append("attr"))
        self.iface.attributesToolBar().addAction(self.a_attr)
    def unload(self):
        for a in (self.a_buffer, self.a_cfg, self.a_disabled, self.sub.menuAction()):
            self.iface.removePluginMenu("PAL &Dummy Tools", a)
        self.iface.removeToolBarIcon(self.a_buffer)
        self.tb.deleteLater()
        self.iface.removeVectorToolBarIcon(self.a_vec)
        self.iface.attributesToolBar().removeAction(self.a_attr)
