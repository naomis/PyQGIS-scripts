import re
import os
import pandas as pd
import shutil
from qgis.core import (
    QgsProject,
    QgsVectorLayer,
    QgsRasterLayer,
    QgsLayerTreeLayer,
    QgsWkbTypes, QgsVectorFileWriter
    , QgsRasterFileWriter, QgsVectorLayer, 
    QgsRasterLayer, QgsRasterPipe)
from qgis.PyQt.QtWidgets import QProgressDialog
from qgis.PyQt.QtCore import Qt, QEventLoop




NEW_PROJECT_PATH = r"D:\Vietnam Structure Test\Vietnam project.qgz"



# ------------------------------------------------------------------
# HELPERS
# ------------------------------------------------------------------
def sanitize(name):
    """Sanitize group names for safe usage."""
    return re.sub(r"[^\w\- ]+", "_", name).strip()


def is_background_layer(layer):
    """
    Returns True if a layer is a background/basemap (Google, OSM, etc.)
    """
    if not layer:
        return False
    name = layer.name().lower()
    provider = layer.providerType().lower()
    return any(x in name for x in ["google", "osm", "bing"]) or provider in ["wms", "xyz"]



def walk_tree(group, parent_path=None):
    if parent_path is None:
        parent_path = []

    for node in group.children():
        if node.nodeType() == node.NodeGroup:
            name = sanitize(node.name())
            yield from walk_tree(node, parent_path + [name])

        elif node.nodeType() == node.NodeLayer:
            layer = node.layer()
            if layer:
                yield layer, parent_path


def save_raster(layer, target_folder):
    src = layer.dataProvider().dataSourceUri().split("|")[0]
    fname = os.path.basename(src)
    dst = os.path.join(target_folder, fname)

    if os.path.exists(dst):
        return dst

    writer = QgsRasterFileWriter(dst)
    pipe = QgsRasterPipe()
    pipe.set(layer.dataProvider().clone())

    writer.writeRaster(
        pipe,
        layer.width(),
        layer.height(),
        layer.extent(),
        layer.crs()
    )

    return dst

def save_vector(layer, target_folder):
    dst = os.path.join(target_folder, f"{sanitize(layer.name())}.shp")

    options = QgsVectorFileWriter.SaveVectorOptions()
    options.driverName = "ESRI Shapefile"
    options.destCRS = layer.crs()

    QgsVectorFileWriter.writeAsVectorFormatV3(
        layer,
        dst,
        QgsProject.instance().transformContext(),
        options
    )

    return dst

def save_table_layer(layer, target_folder):
    """
    Save a no-geometry layer according to the original file extension
    """
    src_path = layer.dataProvider().dataSourceUri().split("|")[0]
    ext = os.path.splitext(src_path)[1].lower()

    dst = os.path.join(target_folder, f"{sanitize(layer.name())}{ext}")
    print(dst)
    print(ext)
    if ext in [".csv", ".txt"]:
        with open(dst, "w", encoding="utf-8") as f:
            f.write(",".join([f.name() for f in layer.fields()]) + "\n")
            for feat in layer.getFeatures():
                f.write(",".join(map(str, feat.attributes())) + "\n")

    elif ext in [".xlsx", ".xls"]:
        
        attrs = [feat.attributes() for feat in layer.getFeatures()]
        df = pd.DataFrame(attrs, columns=[f.name() for f in layer.fields()])
        df.to_excel(dst, index=False)

    else:
        # fallback to CSV
        print(f"⚠ Unknown extension {ext}, saving as CSV")
        dst = os.path.join(target_folder, f"{sanitize(layer.name())}.csv")
        with open(dst, "w", encoding="utf-8") as f:
            f.write(",".join([f.name() for f in layer.fields()]) + "\n")
            for feat in layer.getFeatures():
                f.write(",".join(map(str, feat.attributes())) + "\n")

    return dst




def save_layer(layer, target_folder):
    if layer.type() == layer.RasterLayer:
        return save_raster(layer, target_folder)

    if layer.type() == layer.VectorLayer:
        

        if layer.geometryType() == QgsWkbTypes.NoGeometry or layer.wkbType() == QgsWkbTypes.NoGeometry:
            print("Right in Table")
            return save_table_layer(layer, target_folder)
        else:
            print("Right in Vector")
            return save_vector(layer, target_folder)


def add_layer_to_project(new_project, new_root, saved_path, layer_name, group_path):
    if saved_path.lower().endswith((".tif", ".tiff")):
        from qgis.core import QgsRasterLayer
        layer = QgsRasterLayer(saved_path, layer_name)
    else:
        from qgis.core import QgsVectorLayer
        layer = QgsVectorLayer(saved_path, layer_name, "ogr")

    if not layer.isValid():
        print(f"❌ Could not add layer: {saved_path}")
        return None

    # 🔴 THIS IS THE MISSING PART
    new_project.addMapLayer(layer, False)
    # Ensure the group exists
    current_group = new_root
    for g in group_path:
        found = current_group.findGroup(g)
        if not found:
            found = current_group.addGroup(g)
        current_group = found

    current_group.addLayer(layer)
    return layer

def retarget_layer(layer, new_path):
    layer.setDataSource(
        new_path,
        layer.name(),
        layer.providerType()
    )


# ------------------------------------------------------------------
# MAIN
# ------------------------------------------------------------------
# Load the current project (detached copy)



src_project = QgsProject.instance()

if not src_project.fileName():
    raise RuntimeError("Project must be saved before running the script.")



base_folder = os.path.dirname(NEW_PROJECT_PATH)
os.makedirs(base_folder, exist_ok=True)
shutil.copy2(src_project.fileName(), NEW_PROJECT_PATH)


new_project = QgsProject()
new_project.read(NEW_PROJECT_PATH)
new_root = new_project.layerTreeRoot()


layers_to_process = list(walk_tree(new_root))

for layer, group_path in layers_to_process:

    if is_background_layer(layer):
        continue   # skip basemaps entirely
    folder = os.path.join(base_folder, *group_path)
    os.makedirs(folder, exist_ok=True)

    saved = save_layer(layer, folder)
    if saved:
        retarget_layer(layer, saved)
        print(f"✅ Relocated datasource: {saved}")



new_project.write()
print(f"🎉 Fully cloned project saved: {NEW_PROJECT_PATH}")



