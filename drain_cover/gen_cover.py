import math
import cadquery as cq

# ==========================================
# Parametric Dimensions (in inches)
# ==========================================
cyl_outer_dia = 2.75
cyl_wall_thickness = 0.125  # Assumed wall thickness (2.5" inner diameter)
cyl_length = 4.0

disk_dia = 6.0
disk_thickness = 0.25

hole_dia = 0.5
hole_clearance = 0.15  # Minimum material margin from edges and between holes

# ==========================================
# 1. Build the Base Disk (End Cap)
# ==========================================
# Centered at the origin, extruded upward along the Z-axis
disk = cq.Workplane("XY").circle(disk_dia / 2.0).extrude(disk_thickness)

# ==========================================
# 2. Build the Hollow Cylinder
# ==========================================
# Starts on the top face of the disk and extends upward
cyl_inner_dia = cyl_outer_dia - (2.0 * cyl_wall_thickness)

cylinder = (
    cq.Workplane("XY")
    .workplane(offset=disk_thickness)
    .circle(cyl_outer_dia / 2.0)
    .circle(cyl_inner_dia / 2.0)
    .extrude(cyl_length)
)

# Combine the disk and cylinder into a single solid body
part = disk.union(cylinder)

# ==========================================
# 3. Cut the Center Bore Through the Disk
# ==========================================
# Opens the disk to match the hollow interior of the cylinder
part = (
    part.faces(">Z")
    .workplane()
    .circle(cyl_inner_dia / 2.0)
    .cutThruAll()
)

# ==========================================
# 4. Populate 0.5" Holes Across the Disk
# ==========================================
# Calculate the usable radial band on the disk outside the cylinder wall
min_radius = (cyl_outer_dia / 2.0) + (hole_dia / 2.0) + hole_clearance
max_radius = (disk_dia / 2.0) - (hole_dia / 2.0) - hole_clearance

# Determine how many concentric rings of holes fit in the available space
radial_span = max_radius - min_radius
min_pitch = hole_dia + hole_clearance
num_rings = max(1, int(radial_span // min_pitch) + 1)

hole_centers = []

for i in range(num_rings):
    if num_rings == 1:
        r = (min_radius + max_radius) / 2.0
    else:
        r = min_radius + i * (radial_span / (num_rings - 1))
    
    # Calculate maximum holes that fit around this circumference without overlapping
    circumference = 2.0 * math.pi * r
    num_holes = int(circumference // min_pitch)
    
    # Offset every other ring by half a step for better packing
    angle_offset = (math.pi / num_holes) if (i % 2 == 1) else 0.0
    
    for j in range(num_holes):
        theta = (2.0 * math.pi * j / num_holes) + angle_offset
        x = r * math.cos(theta)
        y = r * math.sin(theta)
        hole_centers.append((x, y))

# Cut all calculated holes through the disk
part = (
    part.faces("<Z")
    .workplane()
    .pushPoints(hole_centers)
    .hole(hole_dia, depth=disk_thickness)
)

# ==========================================
# 5. Export CAD Files
# ==========================================
cq.exporters.export(part, "flanged_perforated_cylinder.step")
cq.exporters.export(part, "flanged_perforated_cylinder.stl")

print(f"Successfully generated model with {len(hole_centers)} holes.")
