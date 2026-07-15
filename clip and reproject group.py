import os
import processing
from qgis.core import QgsProject, QgsVectorFileWriter, QgsVectorLayer
from osgeo import ogr

# Input and output
input_gpkg = r"D:\\Luang Prabang OSM\\OSM Data\\laos.gpkg"
output_gpkg = r"D:\\Luang Prabang OSM\\OSM Data\\laos_projected_clipped.gpkg"

# Ensure output folder exists
os.makedirs(os.path.dirname(output_gpkg), exist_ok=True)

# Delete old GeoPackage if it exists
if os.path.exists(output_gpkg):
    os.remove(output_gpkg)

# Create an empty GeoPackage container first
gpkg_driver = ogr.GetDriverByName("GPKG")
if gpkg_driver is None:
    raise Exception("OGR GPKG driver is not available")
output_ds = gpkg_driver.CreateDataSource(output_gpkg)
if output_ds is None:
    raise Exception(f"Failed to create output GeoPackage: {output_gpkg}")
output_ds = None

# Clip layer
clip_layer_path = r"D:\\Luang Prabang OSM\\shapefile\\Lao_Louangphrabang.shp"
clip_layer = QgsVectorLayer(clip_layer_path, "clip", "ogr")
if not clip_layer.isValid():
    raise Exception("Clip layer not valid")

# Reproject clip layer in memory
clip_layer = processing.run(
    "native:reprojectlayer",
    {
        "INPUT": clip_layer,
        "TARGET_CRS": "EPSG:32648",
        "OUTPUT": "memory:"
    }
)["OUTPUT"]

# List layers in input GeoPackage
gpkg_ds = ogr.Open(input_gpkg)
if gpkg_ds is None:
    raise Exception(f"Failed to open input GeoPackage: {input_gpkg}")
layer_names = [gpkg_ds.GetLayerByIndex(i).GetName() for i in range(gpkg_ds.GetLayerCount())]
print(layer_names)

for layer_name in layer_names:
    # Load layer
    print(layer_name)
    layer = QgsVectorLayer(f"{input_gpkg}|layername={layer_name}", layer_name, "ogr")
    if not layer.isValid():
        print(f"Skipping invalid layer: {layer_name}")
        continue
    if layer.geometryType() == -1:
        print(f"Skipping non-spatial layer: {layer_name}")
        continue

    # Reproject layer
    reproj = processing.run(
        "native:reprojectlayer",
        {
            "INPUT": layer,
            "TARGET_CRS": "EPSG:32648",
            "OUTPUT": "memory:"
        }
    )["OUTPUT"]

    # Clip to memory first, then explicitly write the result to the GeoPackage.
    clipped = processing.run(
        "native:clip",
        {
            "INPUT": reproj,
            "OVERLAY": clip_layer,
            "OUTPUT": "memory:"
        }
    )["OUTPUT"]

    save_options = QgsVectorFileWriter.SaveVectorOptions()
    save_options.driverName = "GPKG"
    save_options.layerName = layer_name
    save_options.fileEncoding = "UTF-8"
    save_options.actionOnExistingFile = QgsVectorFileWriter.CreateOrOverwriteLayer

    writer_result = QgsVectorFileWriter.writeAsVectorFormatV3(
        clipped,
        output_gpkg,
        QgsProject.instance().transformContext(),
        save_options,
    )
    # QGIS versions differ: this can return (err), (err, msg), or (err, new_path, msg).
    if isinstance(writer_result, tuple):
        err_code = writer_result[0]
        err_msg = writer_result[-1] if len(writer_result) > 1 else ""
    else:
        err_code = writer_result
        err_msg = ""

    if err_code != QgsVectorFileWriter.NoError:
        print(f"Failed writing layer '{layer_name}' to GeoPackage: {err_msg}")
    else:
        print(f"Saved layer '{layer_name}'")

print("✅ All layers have been reprojected, clipped, and saved to the new GeoPackage.")