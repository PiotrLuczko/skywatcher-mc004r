#!/usr/bin/env python3
"""Simple 3D models (VRML) of vertical jacks missing from the KiCad library. Only for the 3D preview and checking
the height. Run: python3 lib/gen_jack3d.py -> lib/3d/<footprint name>.wrl (pcbgen picks them by name)."""
from pathlib import Path

U = 2.54  # a VRML unit in KiCad = 0.1 inch


def box(x0, y0, z0, x1, y1, z1, color):
    # coordinates in mm, footprint frame (y down) -> VRML (y up)
    p = [(x, -y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    pts = ', '.join(f'{x / U:.4f} {y / U:.4f} {z / U:.4f}' for x, y, z in p)
    faces = '0 1 3 2 -1, 4 6 7 5 -1, 0 4 5 1 -1, 2 3 7 6 -1, 0 2 6 4 -1, 1 5 7 3 -1'
    return (f'Shape {{ appearance Appearance {{ material Material {{ diffuseColor {color} }} }}\n'
            f'  geometry IndexedFaceSet {{ solid FALSE coord Coordinate {{ point [ {pts} ] }} coordIndex [ {faces} ] }} }}\n')


def jack(name, body, h, opening):
    """Body = (x0, y0, x1, y1), height h; plug opening (the opening rectangle) in the top wall."""
    x0, y0, x1, y1 = body
    ox0, oy0, ox1, oy1 = opening
    s = box(x0, y0, 0, x1, y1, h, '0.12 0.12 0.12') + box(ox0, oy0, h - 0.02, ox1, oy1, h + 0.05, '0.0 0.0 0.0')
    Path(__file__).parent.joinpath('3d', f'{name}.wrl').write_text('#VRML V2.0 utf8\n' + s)


# dimensions from the manufacturer drawings (On-Shore PJ012, Same Sky PJ-006A)
jack('RJ45_OST_PJ012-8P8CX_Vertical', (-3.305, -3.67, 12.195, 12.83), 16.38, (-1.4, 0.5, 10.3, 11.5))
jack('RJ12_OST_PJ012-6P6CX_Vertical', (-3.555, -1.13, 9.905, 15.37), 16.38, (-1.6, 3.0, 7.95, 14.0))
jack('BarrelJack_SameSky_PJ-006A_Vertical', (-4.35, -4.3, 4.35, 6.4), 13.2, (-3.1, -3.1, 3.1, 3.1))
