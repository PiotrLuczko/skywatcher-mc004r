#!/usr/bin/env python3
"""Proste modele 3D (VRML) gniazd pionowych, których brak w bibliotece KiCad. Tylko do podglądu 3D i przymiarki
wysokości. Uruchom: python3 lib/gen_jack3d.py -> lib/3d/<nazwa footprintu>.wrl (pcbgen podstawia je po nazwie)."""
from pathlib import Path

U = 2.54  # jednostka VRML w KiCad = 0,1 cala


def box(x0, y0, z0, x1, y1, z1, color):
    # współrzędne w mm, układ footprintu (y w dół) -> VRML (y w górę)
    p = [(x, -y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    pts = ', '.join(f'{x / U:.4f} {y / U:.4f} {z / U:.4f}' for x, y, z in p)
    faces = '0 1 3 2 -1, 4 6 7 5 -1, 0 4 5 1 -1, 2 3 7 6 -1, 0 2 6 4 -1, 1 5 7 3 -1'
    return (f'Shape {{ appearance Appearance {{ material Material {{ diffuseColor {color} }} }}\n'
            f'  geometry IndexedFaceSet {{ solid FALSE coord Coordinate {{ point [ {pts} ] }} coordIndex [ {faces} ] }} }}\n')


def jack(name, body, h, opening):
    """Korpus body = (x0, y0, x1, y1), wysokość h; otwór na wtyk (prostokąt opening) w górnej ściance."""
    x0, y0, x1, y1 = body
    ox0, oy0, ox1, oy1 = opening
    s = box(x0, y0, 0, x1, y1, h, '0.12 0.12 0.12') + box(ox0, oy0, h - 0.02, ox1, oy1, h + 0.05, '0.0 0.0 0.0')
    Path(__file__).parent.joinpath('3d', f'{name}.wrl').write_text('#VRML V2.0 utf8\n' + s)


# wymiary z rysunków producentów (On-Shore PJ012, Same Sky PJ-006A)
jack('RJ45_OST_PJ012-8P8CX_Vertical', (-3.305, -3.67, 12.195, 12.83), 16.38, (-1.4, 0.5, 10.3, 11.5))
jack('RJ12_OST_PJ012-6P6CX_Vertical', (-3.555, -1.13, 9.905, 15.37), 16.38, (-1.6, 3.0, 7.95, 14.0))
jack('BarrelJack_SameSky_PJ-006A_Vertical', (-4.35, -4.3, 4.35, 6.4), 13.2, (-3.1, -3.1, 3.1, 3.1))
