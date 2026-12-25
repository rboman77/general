import numpy as np
from stl import mesh


def generate_nest_hello_wedge(
    filename="nest_hello_10up_15right_2stage_v3a_notched.stl", ):
    # Core dimensions (mm) matching 1st-gen Nest Hello metal backplate
    width = 43.0
    height = 114.0
    min_thickness = 4.0

    # Tilt angles: +20 deg upward pitch, +15 deg rightward yaw
    pitch_rad = np.radians(20.0)
    yaw_rad = np.radians(15.0)

    # Grid resolution for smooth Boolean cutouts
    nx, ny = 172, 456
    x = np.linspace(-width / 2.0, width / 2.0, nx)
    y = np.linspace(-height / 2.0, height / 2.0, ny)
    xx, yy = np.meshgrid(x, y, indexing="ij")

    # Sloped front plane Z(x, y) anchored so minimum thickness is >= 4.0 mm
    z_raw = yy * np.tan(pitch_rad) - xx * np.tan(yaw_rad)
    z_top = z_raw - np.min(z_raw) + min_thickness
    z_bot = np.zeros_like(z_top)

    # 1A. Rear recessed wire-slack pocket (16 mm x 28 mm x 3.5 mm deep)
    wire_pocket = (np.abs(xx) <= 8.0) & (np.abs(yy) <= 14.0)
    z_bot = np.where(wire_pocket, 7.0, z_bot)

    # 1B. Full pass-through hole for doorbell wires (12 mm x 18 mm center slot)
    wire_through = (np.abs(xx) <= 6.0) & (np.abs(yy) <= 9.0)
    z_top = np.where(wire_through, 0.0, z_top)
    z_bot = np.where(wire_through, 0.0, z_bot)

    ## 1. Rear recessed wire pocket (centered, 16 mm x 28 mm x 3.5 mm deep)
    #wire_pocket = (np.abs(xx) <= 8.0) & (np.abs(yy) <= 14.0)
    #z_bot = np.where(wire_pocket, 3.5, z_bot)

    # 2. Wall-mount holes matching existing 2-5/16" (58.74 mm) stucco anchors
    wall_hole_y = 58.74 / 2.0
    for sy in (-wall_hole_y, wall_hole_y):
        r_wall = np.hypot(xx, yy - sy)
        # 4.5 mm through-hole for #6/#8 wall screw
        through = r_wall <= 2.25
        z_top = np.where(through, 0.0, z_top)
        z_bot = np.where(through, 0.0, z_bot)
        # 8.5 mm flat-bottom counterbore leaving 3.2 mm floor above z=0
        cbore = (r_wall > 2.25) & (r_wall <= 4.25)
        z_top = np.where(cbore, np.minimum(z_top, 3.2), z_top)

    # 3. Offset backplate pilot holes (shifted +12 mm Y, 58.74 mm apart, 2.2 mm dia)
    plate_offset_y = -12.0
    for sy in (plate_offset_y - wall_hole_y, plate_offset_y + wall_hole_y):
        r_pilot = np.hypot(xx, yy - sy)
        pilot = r_pilot <= 1.1
        z_top = np.where(pilot, np.minimum(z_top, 1.5), z_top)

    # 4. Self-centering perimeter alignment rim (1.4 mm wall, 1.8 mm proud)
    rim_outer = (np.abs(xx) >= (width / 2.0 - 1.4)) | (np.abs(yy)
                                                       >= (height / 2.0 - 1.4))
    # 5. Bottom-center 8.0 mm release-pin access notch
    bottom_notch = (yy < (-height / 2.0 + 3.0)) & (np.abs(xx) <= 4.0)
    rim_mask = rim_outer & (~bottom_notch)
    z_top = np.where((z_top > z_bot) & rim_mask, z_top + 1.8, z_top)

    # Build watertight triangle mesh from top/bottom heightfields and perimeter walls
    triangles = []

    def add_quad(p1, p2, p3, p4):
        triangles.append([p1, p2, p3])
        triangles.append([p1, p3, p4])

    for i in range(nx - 1):
        for j in range(ny - 1):
            # Top surface
            p00 = [x[i], y[j], z_top[i, j]]
            p10 = [x[i + 1], y[j], z_top[i + 1, j]]
            p11 = [x[i + 1], y[j + 1], z_top[i + 1, j + 1]]
            p01 = [x[i], y[j + 1], z_top[i, j + 1]]
            add_quad(p00, p10, p11, p01)

            # Bottom surface (reversed winding)
            b00 = [x[i], y[j], z_bot[i, j]]
            b10 = [x[i + 1], y[j], z_bot[i + 1, j]]
            b11 = [x[i + 1], y[j + 1], z_bot[i + 1, j + 1]]
            b01 = [x[i], y[j + 1], z_bot[i, j + 1]]
            add_quad(b00, b01, b11, b10)

    # Stitch perimeter edges
    for i in range(nx - 1):
        add_quad(
            [x[i], y[0], z_bot[i, 0]],
            [x[i + 1], y[0], z_bot[i + 1, 0]],
            [x[i + 1], y[0], z_top[i + 1, 0]],
            [x[i], y[0], z_top[i, 0]],
        )
        add_quad(
            [x[i], y[-1], z_top[i, -1]],
            [x[i + 1], y[-1], z_top[i + 1, -1]],
            [x[i + 1], y[-1], z_bot[i + 1, -1]],
            [x[i], y[-1], z_bot[i, -1]],
        )

    for j in range(ny - 1):
        add_quad(
            [x[0], y[j], z_top[0, j]],
            [x[0], y[j + 1], z_top[0, j + 1]],
            [x[0], y[j + 1], z_bot[0, j + 1]],
            [x[0], y[j], z_bot[0, j]],
        )
        add_quad(
            [x[-1], y[j], z_bot[-1, j]],
            [x[-1], y[j + 1], z_bot[-1, j + 1]],
            [x[-1], y[j + 1], z_top[-1, j + 1]],
            [x[-1], y[j], z_top[-1, j]],
        )

    wedge_mesh = mesh.Mesh(np.zeros(len(triangles), dtype=mesh.Mesh.dtype))
    for idx, tri in enumerate(triangles):
        wedge_mesh.vectors[idx] = tri

    wedge_mesh.save(filename)
    print(f"Saved {filename} ({len(triangles)} triangles)")


if __name__ == "__main__":
    generate_nest_hello_wedge()
