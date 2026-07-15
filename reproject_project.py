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

NEW_PROJECT_PATH = r'C:\Users\BERGEREFlorian(G8)\Keran\G8-250267_RCC_Climate_Risk_Assessment_energy_resources_Libreville_Gabon - Tech - Tech\T6-Maps\GIS Final\Project Final.qgz'
NEW_PROJECT_FOLDER = os.path.dirname(NEW_PROJECT_PATH)
os.makedirs(NEW_PROJECT_FOLDER, exist_ok=True)

def sanitize(name):
    """
    Sanitize a string to be a valid filename by replacing invalid characters with underscores.
    Args:
        name (str): The original string.

    Returns:
        str: The sanitized string.
    """
    return re.sub(r'[<>:"/\\|?*]', '_', name)


def export_vector(layer, dst_path):
    """
    Export a vector layer to ESRI Shapefile format.
    Args:
        layer (QgsVectorLayer): The vector layer to export.
        dst_path (str): The destination file path (without extension).
    Returns:
        str: The path to the exported shapefile.
    """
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

    # Prepare the stack of layer to iterate on, next to the new project folder
    project = QgsProject.instance()
    root = project.layerTreeRoot()
    stack = [(root, NEW_PROJECT_FOLDER)]

    # Estimate total layers (non-background only)
    # Iterating over the tree and checking which one is a layer or a group
    total_layers = sum(
        1 for group, _ in stack for node in group.children()
        if node.nodeType() == node.NodeLayer and not is_background_layer(node.layer())
    )

    # The progress bar is not visible during the processing of the script
    progress = QProgressDialog("Exporting layers...", "Cancel", 0, total_layers)
    progress.setWindowModality(Qt.ApplicationModal)
    progress.setMinimumDuration(0)
    current = 0

    while stack:
        group, folder = stack.pop()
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

        if empty and folder != NEW_PROJECT_FOLDER and not os.listdir(folder):
            os.rmdir(folder)

    project.write(NEW_PROJECT_PATH)
    progress.close()
    print("🎉 All done. Project saved as:", NEW_PROJECT_PATH)
    
main()