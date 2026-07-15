import os
from qgis.core import QgsProject, QgsRasterLayer, QgsCoordinateReferenceSystem, QgsRasterFileWriter

input_folder = r"D:\AI model for tree detection\test_annotations"
output_folder = r"D:\AI model for tree detection\test_annotations_reproj"
target_crs = "EPSG:9209"  # ← replace with your orthophoto CRS

os.makedirs(output_folder, exist_ok=True)

for file in os.listdir(input_folder):
    if file.endswith(".tif"):
        in_path = os.path.join(input_folder, file)
        out_path = os.path.join(output_folder, file)

        layer = QgsRasterLayer(in_path, file)
        if not layer.isValid():
            continue

        processing.run("gdal:warpreproject", {
            "INPUT": in_path,
            "TARGET_CRS": QgsCoordinateReferenceSystem(target_crs),
            "RESAMPLING": 0,
            "OUTPUT": out_path
        })

print("✅ All tiles reprojected.")