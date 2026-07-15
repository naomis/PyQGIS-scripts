import os
import processing
from qgis.core import QgsVectorLayer, QgsCoordinateReferenceSystem

dataset_type()

input_folder = r"D:\AI model for tree detection\test_annotations"
output_folder = r"D:\AI model for tree detection\test_annotations_reproj"
target_crs = "EPSG:9209"  # ← replace with your orthophoto CRS

os.makedirs(output_folder, exist_ok=True)

for file in os.listdir(input_folder):
    if file.endswith(".shp"):
        in_path = os.path.join(input_folder, file)
        out_path = os.path.join(output_folder, file)

        # Check existence
        if not os.path.exists(in_path):
            print(f"⚠️ Missing file: {in_path}")
            continue

        # Load vector layer
        layer = QgsVectorLayer(in_path, file, "ogr")
        if not layer.isValid():
            print(f"❌ Invalid layer: {file}")
            continue

        # Run reprojection
        try:
            processing.run("native:reprojectlayer", {
                "INPUT": layer,
                "TARGET_CRS": QgsCoordinateReferenceSystem(target_crs),
                "OUTPUT": out_path
            })
            print(f"✅ Reprojected: {file}")
        except Exception as e:
            print(f"❌ Failed to reproject {file}: {e}")

print("🎯 All shapefiles processed.")
