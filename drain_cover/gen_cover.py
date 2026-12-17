import math
import cadquery as cq
import pathlib

# ==========================================
# Parametric Dimensions (in inches)
# ==========================================
fudge_space = 0.125
cyl_outer_dia = 2.75 - fudge_space
cyl_wall_thickness = 0.125  # Assumed wall thickness (2.5" inner diameter)
cyl_length = 0.5

disk_dia = 4.0
disk_thickness = 0.25

hole_dia = 0.25
hole_clearance = 0.15  # Minimum material margin from edges and between holes

# ==========================================
# 1. Build the Base Disk (End Cap)
# ==========================================
# Solid 6" disk centered at the origin, extruded upward along the Z-axis
disk = cq.Workplane("XY").circle(disk_dia / 2.0).extrude(disk_thickness)

# ==========================================
# 2. Build the Hollow Cylinder
# ==========================================
# Starts on the top face of the disk and extends upward
cyl_inner_dia = cyl_outer_dia - (2.0 * cyl_wall_thickness)

cylinder = (cq.Workplane("XY").workplane(offset=disk_thickness).circle(
    cyl_outer_dia / 2.0).circle(cyl_inner_dia / 2.0).extrude(cyl_length))

# Combine the solid disk and hollow cylinder into a single body
part = disk.union(cylinder)

# ==========================================
# 3. Populate 0.5" Holes Across the Entire Disk
# ==========================================
min_pitch = hole_dia + hole_clearance
max_radius = (disk_dia / 2.0) - (hole_dia / 2.0) - hole_clearance

# Place a center hole at the origin (0, 0)
hole_centers = [(0.0, 0.0)]

# Calculate concentric rings starting from the first clearance ring outside the center hole
num_rings = int(max_radius // min_pitch)

for i in range(1, num_rings + 1):
    # Evenly distribute ring radii from the center out to the outer edge margin
    r = i * (max_radius / num_rings)

    # Calculate maximum holes that fit around this circumference without overlapping
    circumference = 2.0 * math.pi * r
    num_holes = int(circumference // min_pitch)

    # Offset every other ring by half a step for uniform packing
    angle_offset = (math.pi / num_holes) if (i % 2 == 1) else 0.0

    for j in range(num_holes):
        theta = (2.0 * math.pi * j / num_holes) + angle_offset
        x = r * math.cos(theta)
        y = r * math.sin(theta)
        hole_centers.append((x, y))

# Cut all calculated holes through the disk only (depth = disk_thickness)
part = (part.faces("<Z").workplane().pushPoints(hole_centers).hole(
    hole_dia, depth=disk_thickness))

# ==========================================
# 4. Export CAD Files
# ==========================================
cq.exporters.export(part, "perforated_cap_cylinder.step")
cq.exporters.export(part, "perforated_cap_cylinder.stl")

print(
    f"Successfully generated model with {len(hole_centers)} holes across the full disk."
)

INCH_TO_MM = 25.4

# Scale the finished part from inches to millimeters before exporting

save_folder = pathlib.Path('/mnt/c/Users/rboman/Downloads')
part_mm = part.val().scale(INCH_TO_MM)  # type:ignore

cq.exporters.export(part_mm,
                    str(save_folder / "perforated_cap_cylinder_mm_v5.step"))
cq.exporters.export(part_mm,
                    str(save_folder / "perforated_cap_cylinder_mm_v5.stl"))
