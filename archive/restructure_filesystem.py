import os
import re
import shutil
import processing

from qgis.core import (
    QgsProject,
    QgsVectorFileWriter,
    QgsRasterFileWriter,
    QgsRasterPipe,
    QgsWkbTypes,
    QgsTask,
    QgsApplication
)

DATA_ROOT = r"D:\Vietnam SIG"
NEW_PROJECT_PATH = r"D:\Vietnam Structure Test\Vietnam project.qgz"


def sanitize(name):
    return re.sub(r'[<>:"/\\|?*]', "_", name)


def is_background_layer(layer):
    return layer.providerType().lower() in ["wms", "xyz", "wfs", "arcgismapserver"]


def export_vector(layer, dst_path):
    base = os.path.splitext(dst_path)[0]
    shp_path = base + ".shp"

    if os.path.exists(shp_path):
        return shp_path

    context = QgsProject.instance().transformContext()
    options = QgsVectorFileWriter.SaveVectorOptions()
    options.driverName = "ESRI Shapefile"
    options.fileEncoding = "UTF-8"

    err, _ = QgsVectorFileWriter.writeAsVectorFormatV2(
        layer, shp_path, context, options
    )

    if err != QgsVectorFileWriter.NoError:
        raise IOError(f"Vector export failed ({err})")

    return shp_path


def export_table_csv(layer, dst_path):
    base = os.path.splitext(dst_path)[0]
    csv_path = base + ".csv"

    if os.path.exists(csv_path):
        return csv_path

    context = QgsProject.instance().transformContext()
    options = QgsVectorFileWriter.SaveVectorOptions()
    options.driverName = "CSV"
    options.fileEncoding = "UTF-8"
    options.layerOptions = ["GEOMETRY=AS_XY"]

    err, _ = QgsVectorFileWriter.writeAsVectorFormatV2(
        layer, csv_path, context, options
    )

    if err != QgsVectorFileWriter.NoError:
        raise IOError(f"CSV export failed ({err})")

    return csv_path


def export_table_xlsx(layer, xlsx_path):
    if os.path.exists(xlsx_path):
        return

    processing.run(
        "native:savefeatures",
        {
            "INPUT": layer,
            "OUTPUT": xlsx_path
        }
    )


def export_raster(layer, dst_path):
    prov = layer.dataProvider()
    pipe = QgsRasterPipe()
    pipe.set(prov.clone())

    writer = QgsRasterFileWriter(dst_path)
    err = writer.writeRaster(
        pipe,
        prov.xSize(),
        prov.ySize(),
        prov.extent(),
        prov.crs()
    )

    if err != QgsRasterFileWriter.NoError:
        raise IOError(f"Raster export failed ({err})")


class ExportProjectTask(QgsTask):
    def __init__(self):
        super().__init__("Export QGIS project layers", QgsTask.CanCancel)
        self.total = 0
        self.current = 0

    def run(self):
        print("🚀 Starting export task...")
        project = QgsProject.instance()
        root = project.layerTreeRoot()
        stack = [(root, DATA_ROOT)]

        os.makedirs(DATA_ROOT, exist_ok=True)

        # count layers
        def count_layers(group):
            c = 0
            for n in group.children():
                if n.nodeType() == n.NodeGroup:
                    c += count_layers(n)
                elif n.nodeType() == n.NodeLayer:
                    if n.layer() and not is_background_layer(n.layer()):
                        c += 1
            return c

        self.total = count_layers(root)

        while stack:
            if self.isCanceled():
                return False

            group, folder = stack.pop()
            os.makedirs(folder, exist_ok=True)
            empty = True

            for node in group.children():
                if self.isCanceled():
                    return False

                if node.nodeType() == node.NodeGroup:
                    sub = os.path.join(folder, sanitize(node.name()))
                    stack.append((node, sub))

                elif node.nodeType() == node.NodeLayer:
                    layer = node.layer()
                    if not layer or is_background_layer(layer):
                        continue

                    src = layer.dataProvider().dataSourceUri().split("|")[0]
                    fname = os.path.basename(src)
                    dst = os.path.join(folder, fname)

                    try:
                        # Vector
                        if layer.type() == layer.VectorLayer:
                            provider = layer.providerType().lower()
                            print(provider)
                            if layer.geometryType() == QgsWkbTypes.NoGeometry:
                                if provider in ["delimitedtext", "csv"]:
                                    table_path = export_table_csv(layer, dst)
                                    layer.setDataSource(table_path, layer.name(), "delimitedtext")

                                elif provider in ["ogr", "xlsx"]:
                                    table_path = dst + ".xlsx"
                                    export_table_xlsx(layer, table_path)
                                    layer.setDataSource(table_path, layer.name(), "ogr")
                            else:
                                shp = export_vector(layer, dst)
                                layer.setDataSource(shp, layer.name(), layer.providerType())

                        # Raster
                        else:
                            export_raster(layer, dst)
                            layer.setDataSource(dst, layer.name(), layer.providerType())

                        empty = False

                    except Exception as e:
                        print(f"⚠ {layer.name()}: {e}")

                    self.current += 1
                    self.setProgress(100 * self.current / self.total)

            if empty and folder != DATA_ROOT and not os.listdir(folder):
                os.rmdir(folder)

        project.write(NEW_PROJECT_PATH)
        return True

    def finished(self, ok):
        if ok:
            print("🎉 Export completed successfully")
        else:
            print("🚫 Export cancelled")


QgsApplication.taskManager().addTask(ExportProjectTask())
for _ in range(100):
    QCoreApplication.processEvents()