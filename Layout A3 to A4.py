from qgis.core import (QgsProject, QgsLayoutSize, 
QgsLayoutItem, QgsLayoutItemMap, QgsLayoutPoint, 
QgsUnitTypes, QgsLayoutItemLabel, QgsLayoutItemLegend,
QgsLegendSettings, QgsLegendStyle)


from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont

import re




project = QgsProject.instance()
manager = project.layoutManager()

source_layout_name = "A3 - Koppen Geiger"
target_layout_name = re.sub(r'\bA3\b', 'A4', source_layout_name)


project = QgsProject.instance()
layout_manager = project.layoutManager()
print(layout_manager.layouts())

original_layout = layout_manager.layoutByName(source_layout_name)
if original_layout is None:
    raise Exception(f"{source_layout_name} not found.")
duplicated_layout = layout_manager.layoutByName(target_layout_name)


if duplicated_layout is not None:
    layout_manager.removeLayout(duplicated_layout)
    print("layout removed")
# Duplicate it
duplicated_layout = layout_manager.duplicateLayout(original_layout,target_layout_name)
print(duplicated_layout)

def scale_layout_to_a4(layout):
    """Scale a duplicated layout from A3 to A4 landscape (including items and fonts)."""

    # A3 landscape size in mm
    a3_width, a3_height = 420, 297
    # A4 landscape size in mm
    a4_width, a4_height = 297, 210

    # Scaling factors
    scale_x = a4_width / a3_width
    scale_y = a4_height / a3_height
    
    # Scale each item
    for item in layout.items():
        # Skip if not a layout item
        if not hasattr(item, "positionWithUnits") or not hasattr(item, "sizeWithUnits"):
            continue
        
        print(item.displayName())
        # Scale position
        print("Regarding position")
        pos = item.positionWithUnits()
        print(pos)
        new_x = pos.x() * scale_x
        new_y = pos.y() * scale_y
        item.attemptMove(QgsLayoutPoint(new_x, new_y, QgsUnitTypes.LayoutMillimeters))
        print(item.positionWithUnits())
        # Scale size
        print('Regarding size')
        size = item.sizeWithUnits()
        print(size)
        new_w = size.width() * scale_x
        new_h = size.height() * scale_y
        item.attemptResize(QgsLayoutSize(new_w, new_h, QgsUnitTypes.LayoutMillimeters))
        print(item.sizeWithUnits())
        # Adjust font size if item has text
        if isinstance(item, QgsLayoutItemLabel) or hasattr(item, "setFont"):
            font = item.font()
            font.setPointSizeF(font.pointSizeF() * (scale_x + scale_y) / 2.0)
            item.setFont(font)

        # Scale legend symbol sizes
        if isinstance(item, QgsLayoutItemScaleBar):
            # item.setHeight(item.height()*scale_y)
            item.setMaximumBarWidth(item.maximumBarWidth() * scale_x)
        if isinstance(item, QgsLayoutItemLegend):
            # item.setSymbolHeight(item.symbolHeight() * scale_y)
            # item.setSymbolWidth(item.symbolWidth() * scale_x)
            apply_custom_legend_style(item, (scale_x+scale_y)/2)
            
            
            # Here there should be somehting to scale down the legend color rampsMap
            # I have not find the method for it so far
            # https://gis.stackexchange.com/questions/464170/adjust-symbol-size-for-color-ramp-in-print-layout-legend-with-python
            # The link up there should help as they succeeded doing it

            
            
    layout.refresh()
    
    

def apply_custom_legend_style(legend: QgsLayoutItemLegend, scale_factor):
    """Recreate legend style with full font control"""

    # Title font
    title_font = QFont("Arial", int(18 * scale_factor), QFont.Bold)
    legend.setStyleFont(QgsLegendStyle.Title, title_font)

    # Group font
    group_font = QFont("Arial", int(14*scale_factor), QFont.Bold)
    legend.setStyleFont(QgsLegendStyle.Group, group_font)

    # Subgroup font
    subgroup_font = QFont("Arial", int(10*scale_factor), QFont.Normal)
    legend.setStyleFont(QgsLegendStyle.Subgroup, subgroup_font)

    # Item font
    item_font = QFont("Arial", int(10*scale_factor))
    legend.setStyleFont(QgsLegendStyle.SymbolLabel, item_font)
    
    legend.setSymbolWidth(legend.symbolWidth() * scale_factor)
    legend.setSymbolHeight(legend.symbolHeight() * scale_factor)

    legend.setBoxSpace(legend.boxSpace()*scale_factor)
    
    
# Scale to A4 (210 × 297 mm portrait)
scale_layout_to_a4(duplicated_layout)