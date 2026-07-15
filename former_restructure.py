import os
import re
import shutil
from qgis.core import (
    QgsProject,
    QgsVectorFileWriter,
    QgsRasterFileWriter,
    QgsRasterPipe,
    QgsCoordinateTransformContext
)
from qgis.PyQt.QtWidgets import QProgressDialog
from qgis.PyQt.QtCore import Qt, QEventLoop

NEW_PROJECT_PATH = r'D:\Djibouti GIS2\New Djibouti project.qgz'
DATA_ROOT = os.path.dirname(NEW_PROJECT_PATH)
os.makedirs(DATA_ROOT, exist_ok=True)

def sanitize(name):
    return re.sub(r'[<>:"/\\|?*]', '_', name)

# def export_vector(layer, dst_path):
#     base = os.path.splitext(dst_path)[0]
#     QgsVectorFileWriter.deleteShapeFile(base)
#     err = QgsVectorFileWriter.writeAsVectorFormat(
#         layer, dst_path, "UTF-8", layer.crs(), "ESRI Shapefile"
#     )
#     if err != QgsVectorFileWriter.NoError:
#         raise IOError(f"Vector export failed for {layer.name()} (error code {err})")

def export_vector(layer, dst_path):
    base = os.path.splitext(dst_path)[0]
    shp_path = base + ".shp"

    if os.path.exists(shp_path):
        print(f"🔄 File already exists: \n{shp_path}")
        return shp_path

    context = QgsProject.instance().transformContext()
    options = QgsVectorFileWriter.SaveVectorOptions()
    options.driverName = "ESRI Shapefile"
    options.fileEncoding = "UTF-8"

    err, _ = QgsVectorFileWriter.writeAsVectorFormatV2(layer, shp_path, context, options)

    if err == QgsVectorFileWriter.NoError:
        return shp_path
    elif err == 3:
        raise IOError("⚠ The layer is on memory so it cannot be saved properly as there is no existing path in the former the project. But it is still on memory in the new project") 
    elif err == 8:
        raise IOError("❌ Invalid layer ")
    else:
        raise IOError(f"Vector export failed for {layer.name()} (error code {err})") 


def export_raster(layer, dst_path):
    prov = layer.dataProvider()
    pipe = QgsRasterPipe()
    pipe.set(prov.clone())
    writer = QgsRasterFileWriter(dst_path)
    err = writer.writeRaster(
        pipe, prov.xSize(), prov.ySize(), prov.extent(), prov.crs()
    )
    if err != QgsRasterFileWriter.WriterError.NoError:
        raise IOError(f"Raster export failed for {layer.name()} (error code {err})")

def fallback_copy(layer, dst_path):
    try:
        src = layer.dataProvider().dataSourceUri().split('|')[0]
        if os.path.isfile(src):
            shutil.copy2(src, dst_path)
            print(f"📁 Copied {layer.name()} as fallback.")
            return True
    except Exception as e:
        print(f"⚠️ Could not copy {layer.name()}: {e}")
    return False

def is_background_layer(layer):
    return layer.providerType().lower() in ['wms', 'xyz', 'wfs', 'arcgismapserver']

def main():
    project = QgsProject.instance()
    root = project.layerTreeRoot()
    stack = [(root, DATA_ROOT)]

    # Estimate total layers (non-background only)
    total_layers = sum(
        1 for g, _ in stack for n in g.children()
        if n.nodeType() == n.NodeLayer and not is_background_layer(n.layer())
    )

    progress = QProgressDialog("Exporting layers...", "Cancel", 0, total_layers)
    progress.setWindowModality(Qt.ApplicationModal)
    progress.setMinimumDuration(0)
    current = 0

    while stack:
        group, folder = stack.pop()
        os.makedirs(folder, exist_ok=True)
        empty = True

        for node in group.children():
            if node.nodeType() == node.NodeGroup:
                name = sanitize(node.name())
                subfolder = os.path.join(folder, name)
                stack.append((node, subfolder))

            elif node.nodeType() == node.NodeLayer:
                layer = node.layer()
                if not layer or is_background_layer(layer):
                    continue

                src = layer.dataProvider().dataSourceUri().split('|')[0]
                fname = os.path.basename(src)
                dst = os.path.join(folder, fname)

                try:
                    if layer.type() == layer.VectorLayer:
                        shape_path = export_vector(layer, dst)
                        layer.setDataSource(shape_path, layer.name(), layer.providerType())
                        print(f"✅ Updated data source for {layer.name()}")
                        empty = False
                    else:
                     
                        export_raster(layer, dst)
                        layer.setDataSource(dst, layer.name(), layer.providerType())
                        print(f"✅ Updated data source for {layer.name()}")
   
                        empty = False
                except Exception as e:
                    print(f"⚠ {layer.name()}: {e}")

                current += 1
                progress.setValue(current)
                QEventLoop().processEvents()
                if progress.wasCanceled():
                    print("🚫 Export cancelled.")
                    return

        if empty and folder != DATA_ROOT and not os.listdir(folder):
            os.rmdir(folder)

    project.write(NEW_PROJECT_PATH)
    progress.close()
    print("🎉 All done. Project saved as:", NEW_PROJECT_PATH)
    
main()