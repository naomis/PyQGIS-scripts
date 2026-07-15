from qgis.PyQt.QtWidgets import QAction
from qgis.core import QgsProject
from qgis.utils import iface

def toggle_layer():
    layer = QgsProject.instance().mapLayersByName("Contour_lines")[0]
    node = QgsProject.instance().layerTreeRoot().findLayer(layer.id())
    node.setItemVisibilityChecked(not node.isVisible())

action = QAction("Toggle MyLayer", iface.mainWindow())
action.setShortcut("Ctrl+W")   # ← THIS IS THE SHORTCUT
action.triggered.connect(toggle_layer)

iface.addPluginToMenu("Custom shortcuts", action)
iface.addToolBarIcon(action)

# for action in iface.mainWindow().findChildren(type(iface.actionPan())):
#     if action.text() == "Toggle MyLayer":
#         iface.removeToolBarIcon(action)
#         iface.removePluginMenu("Custom shortcuts", action)
