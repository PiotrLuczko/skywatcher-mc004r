#!/usr/bin/env python3
"""Porządkuje opisy (silkscreen) na gotowej, poprowadzonej płytce; ścieżek nie rusza.

  python3 fix_silk.py <plik.kicad_pcb> [--min 0.8]

- przenosi na warstwę Fab fragmenty obrysów elementów wystające poza płytkę (np. złącza wystające za krawędź),
- dla każdego oznaczenia (R12, U5...) i napisu (ICSP, 5V...) zostawia je, jeśli nie koliduje; inaczej szuka
  wolnego miejsca obok elementu / w pobliżu, zmniejszając czcionkę do --min mm; gdy się nie da: ukrywa
  (oznaczenie zostaje na warstwie montażowej Fab i w pliku pozycji).
"""
import gc, os, sys
from collections import defaultdict
from pathlib import Path
import pcbnew

MM = pcbnew.FromMM
TO = pcbnew.ToMM
PAD_GAP = 0.15     # odstęp opisu od pól (maska)
SILK_GAP = 0.15    # odstęp między opisami
EDGE_GAP = 0.3     # od krawędzi płytki
CELL = 2.0


class Grid:
    def __init__(self):
        self.cells = defaultdict(list)

    def _keys(self, r):
        for i in range(int(r[0] // CELL), int(r[2] // CELL) + 1):
            for j in range(int(r[1] // CELL), int(r[3] // CELL) + 1):
                yield i, j

    def add(self, r, tag=None):
        for k in self._keys(r):
            self.cells[k].append((r, tag))

    def hit(self, r, ignore=None):
        for k in self._keys(r):
            for o, tag in self.cells[k]:
                if tag is not None and tag == ignore:
                    continue
                if r[0] < o[2] and o[0] < r[2] and r[1] < o[3] and o[1] < r[3]:
                    return True
        return False


def rect(bb, grow=0.0):
    return (TO(bb.GetLeft()) - grow, TO(bb.GetTop()) - grow, TO(bb.GetRight()) + grow, TO(bb.GetBottom()) + grow)


def seg_rects(shape, grow):
    """Prostokąty obejmujące kształt opisu (odcinek: wąski, nie cały bbox)."""
    w = TO(shape.GetWidth()) / 2 + grow
    if shape.GetShape() == pcbnew.SHAPE_T_SEGMENT:
        a, b = shape.GetStart(), shape.GetEnd()
        x0, y0, x1, y1 = TO(a.x), TO(a.y), TO(b.x), TO(b.y)
        n = max(1, int(max(abs(x1 - x0), abs(y1 - y0)) / 1.0))
        out = []
        for i in range(n):
            xa, ya = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n
            xb, yb = x0 + (x1 - x0) * (i + 1) / n, y0 + (y1 - y0) * (i + 1) / n
            out.append((min(xa, xb) - w, min(ya, yb) - w, max(xa, xb) + w, max(ya, yb) + w))
        return out
    return [rect(shape.GetBoundingBox(), grow)]


def main(pcb, min_size):
    gc.disable()                          # usunięte obiekty KiCad + GC Pythona = segfault
    b = pcbnew.LoadBoard(str(pcb))
    outline = pcbnew.SHAPE_POLY_SET()
    b.GetBoardPolygonOutlines(outline)

    def inside(r, m=EDGE_GAP):
        pts = [(r[0] - m, r[1] - m), (r[2] + m, r[1] - m), (r[0] - m, r[3] + m), (r[2] + m, r[3] + m),
               ((r[0] + r[2]) / 2, r[1] - m), ((r[0] + r[2]) / 2, r[3] + m)]
        return all(outline.Contains(pcbnew.VECTOR2I(MM(x), MM(y))) for x, y in pts)

    silk = {pcbnew.F_SilkS: 'F', pcbnew.B_SilkS: 'B'}
    grids = {'F': Grid(), 'B': Grid()}
    removed = 0
    padgrid = {'F': Grid(), 'B': Grid()}             # pola i otwory: obrys elementu nie może na nie wchodzić
    for pad in b.GetPads():
        r = rect(pad.GetBoundingBox(), 0.05)
        for side, layer in (('F', pcbnew.F_Mask), ('B', pcbnew.B_Mask)):
            if pad.IsOnLayer(layer) or (pad.HasHole() and not pad.IsOnCopperLayer()):
                padgrid[side].add(r)
    # 1) obrysy elementów: poza płytką albo na polu/otworze -> na warstwę Fab; reszta = przeszkody
    for fp in b.GetFootprints():
        for it in list(fp.GraphicalItems()):
            if it.GetLayer() in silk and isinstance(it, pcbnew.PCB_SHAPE):
                rs = seg_rects(it, 0)
                if it.GetShape() == pcbnew.SHAPE_T_CIRCLE:      # okrąg: sprawdzamy obwód, nie cały prostokąt
                    import math
                    c, rad = it.GetCenter(), TO(it.GetRadius())
                    rs = [(TO(c.x) + rad * math.cos(a) - 0.1, TO(c.y) + rad * math.sin(a) - 0.1,
                           TO(c.x) + rad * math.cos(a) + 0.1, TO(c.y) + rad * math.sin(a) + 0.1)
                          for a in [k * math.pi / 18 for k in range(36)]]
                if not all(inside(r, 0.0) for r in rs) or any(padgrid[silk[it.GetLayer()]].hit(r) for r in rs):
                    it.SetLayer(pcbnew.F_Fab if it.GetLayer() == pcbnew.F_SilkS else pcbnew.B_Fab)   # przenieś na Fab
                    removed += 1
                    continue
                for r in seg_rects(it, SILK_GAP):
                    grids[silk[it.GetLayer()]].add(r, fp.GetReference())
    for pad in b.GetPads():
        r = rect(pad.GetBoundingBox(), PAD_GAP)
        for side, layer in (('F', pcbnew.F_Mask), ('B', pcbnew.B_Mask)):
            if pad.IsOnLayer(layer):
                grids[side].add(r, ('pad', pad.GetParentFootprint().GetReference()))
    for fp in b.GetFootprints():                         # otwory montażowe (bez pól)
        if 'MountingHole' in fp.GetFPIDAsString():
            for side in 'FB':
                grids[side].add(rect(fp.GetBoundingBox(), 0.2), ('hole', fp.GetReference()))
    # napisy płytki (tytuły sekcji, etykiety), które nie kolidują z elementami: zostają na miejscu,
    # a linie sekcji przerywają się wokół nich
    prekept = set()
    for d in b.GetDrawings():
        if isinstance(d, pcbnew.PCB_TEXT) and d.GetLayer() in silk:
            r = rect(d.GetBoundingBox(), 0.0)
            side = silk[d.GetLayer()]
            if inside(r) and not grids[side].hit(r):
                grids[side].add(rect(d.GetBoundingBox(), SILK_GAP), 'text')
                prekept.add(d.m_Uuid.AsString())
    # linie sekcji: przerwij tam, gdzie przecinają elementy lub inne linie
    secgrid = {'F': Grid(), 'B': Grid()}
    cut = 0
    for d in list(b.GetDrawings()):
        if d.GetLayer() not in silk or not isinstance(d, pcbnew.PCB_SHAPE) or d.GetShape() != pcbnew.SHAPE_T_SEGMENT:
            continue
        side = silk[d.GetLayer()]
        a0, a1 = d.GetStart(), d.GetEnd()
        x0, y0, x1, y1 = TO(a0.x), TO(a0.y), TO(a1.x), TO(a1.y)
        w = TO(d.GetWidth()) / 2
        n = max(1, int(max(abs(x1 - x0), abs(y1 - y0)) / 0.25))
        runs, cur = [], None
        for i in range(n):
            xa, ya = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n
            xb, yb = x0 + (x1 - x0) * (i + 1) / n, y0 + (y1 - y0) * (i + 1) / n
            r = (min(xa, xb) - w, min(ya, yb) - w, max(xa, xb) + w, max(ya, yb) + w)
            free = not grids[side].hit(r) and not secgrid[side].hit(r) and inside(r, 0.0)
            if free:
                cur = [cur[0], (xb, yb)] if cur else [(xa, ya), (xb, yb)]
            elif cur:
                runs.append(cur); cur = None
        if cur:
            runs.append(cur)
        runs = [rn for rn in runs if abs(rn[1][0] - rn[0][0]) + abs(rn[1][1] - rn[0][1]) >= 0.5]
        if len(runs) == 1 and runs[0] == [(x0, y0), (x1, y1)]:
            pass
        else:
            cut += 1
            if not runs:
                d.SetLayer(pcbnew.Dwgs_User)
            for k, ((ax, ay), (bx, by)) in enumerate(runs):
                s = d if k == 0 else pcbnew.PCB_SHAPE(b)
                if k:
                    s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetWidth(d.GetWidth()); s.SetLayer(d.GetLayer()); b.Add(s)
                s.SetStart(pcbnew.VECTOR2I(MM(ax), MM(ay))); s.SetEnd(pcbnew.VECTOR2I(MM(bx), MM(by)))
        for (ax, ay), (bx, by) in runs:
            secgrid[side].add((min(ax, bx) - w - SILK_GAP, min(ay, by) - w - SILK_GAP,
                               max(ax, bx) + w + SILK_GAP, max(ay, by) + w + SILK_GAP))
    for side in 'FB':
        for k, v in secgrid[side].cells.items():
            grids[side].cells[k].extend(v)

    # 2) teksty do ułożenia: oznaczenia elementów i napisy płytki
    items = []
    for fp in b.GetFootprints():
        ref = fp.Reference()
        if 'MountingHole' in fp.GetFPIDAsString():
            ref.SetVisible(False)                        # H1..H4: oznaczenie otworu niepotrzebne na płytce
        elif ref.IsVisible() and ref.GetLayer() in silk:
            items.append(('ref', ref, fp))
    for d in b.GetDrawings():
        if isinstance(d, pcbnew.PCB_TEXT) and d.GetLayer() in silk and d.m_Uuid.AsString() not in prekept:
            items.append(('txt', d, None))
    # duże napisy (tytuły sekcji) najpierw, potem większe elementy
    items.sort(key=lambda it: (it[0] != 'txt', -TO(it[1].GetTextHeight()),
                               -(it[2].GetArea() if it[2] else 0)))

    def bbox_of(t):
        return rect(t.GetBoundingBox(), 0.0)

    def ok(t, side, owner):
        r = bbox_of(t)
        return inside(r) and not grids[side].hit(r)

    moved = shrunk = hidden = 0
    kept = len(prekept)
    for kind, t, fp in items:
        side = silk[t.GetLayer()]
        owner = fp.GetReference() if fp else None
        if ok(t, side, owner):
            grids[side].add(rect(t.GetBoundingBox(), SILK_GAP), 'text'); kept += 1
            continue
        orig_pos, orig_ang = t.GetPosition(), t.GetTextAngleDegrees()
        h0, w0, th0 = t.GetTextHeight(), t.GetTextWidth(), t.GetTextThickness()
        x, y = TO(orig_pos.x), TO(orig_pos.y)
        if fp:
            cx0, cy0, cx1, cy1 = rect(fp.GetBoundingBox(False), 0.0)
        found = False
        sizes = [1.0]
        h = TO(h0)
        while h * sizes[-1] > min_size + 1e-6:
            sizes.append(max(min_size / h, sizes[-1] - 0.15))
        for k in sizes:
            t.SetTextHeight(int(h0 * k)); t.SetTextWidth(int(w0 * k)); t.SetTextThickness(max(int(th0 * k), MM(0.15)))
            for ang in ((0, 90) if kind == 'ref' else (orig_ang,)):
                t.SetTextAngleDegrees(ang)
                tw, th = (lambda r: (r[2] - r[0], r[3] - r[1]))(bbox_of(t))
                cands = []
                if fp:
                    g = 0.25
                    mx, my = (cx0 + cx1) / 2, (cy0 + cy1) / 2
                    cands += [(mx, cy0 - g - th / 2), (mx, cy1 + g + th / 2),
                              (cx0 - g - tw / 2, my), (cx1 + g + tw / 2, my), (mx, my)]
                    for f in (-0.35, 0.35):
                        cands += [(mx + f * (cx1 - cx0), cy0 - g - th / 2), (mx + f * (cx1 - cx0), cy1 + g + th / 2),
                                  (cx0 - g - tw / 2, my + f * (cy1 - cy0)), (cx1 + g + tw / 2, my + f * (cy1 - cy0))]
                    for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                        cands.append((mx + dx * ((cx1 - cx0) / 2 + g + tw / 2), my + dy * ((cy1 - cy0) / 2 + g + th / 2)))
                elif TO(h0) >= 1.5:     # tytuł sekcji: tylko w poziomie, nie przeskakuje linii sekcji
                    for dx in [0] + [s * k * 0.5 for k in range(1, 81) for s in (1, -1)]:
                        cands.append((x + dx, y))
                else:
                    for rr in (0, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0):
                        for dx, dy in ((0, 0), (0, -1), (0, 1), (-1, 0), (1, 0), (-1, -1), (1, -1), (-1, 1), (1, 1)):
                            if rr or (dx, dy) == (0, 0):
                                cands.append((x + dx * rr, y + dy * rr))
                for px, py in cands:
                    t.SetPosition(pcbnew.VECTOR2I(MM(px), MM(py)))
                    if not fp:          # napis płytki: pozycja = punkt zaczepienia
                        pass
                    else:               # oznaczenie: wyśrodkuj prostokąt na kandydacie
                        r = bbox_of(t)
                        t.Move(pcbnew.VECTOR2I(MM(px - (r[0] + r[2]) / 2), MM(py - (r[1] + r[3]) / 2)))
                    if ok(t, side, owner):
                        found = True
                        break
                if found:
                    break
            if found:
                break
        if found:
            grids[side].add(rect(t.GetBoundingBox(), SILK_GAP), 'text')
            moved += 1
            shrunk += t.GetTextHeight() < h0
        else:
            t.SetPosition(orig_pos); t.SetTextAngleDegrees(orig_ang)
            t.SetTextHeight(h0); t.SetTextWidth(w0); t.SetTextThickness(th0)
            t.SetVisible(False) if kind == 'ref' else t.SetLayer(pcbnew.Cmts_User)
            hidden += 1
    pcbnew.SaveBoard(str(pcb), b)
    pro = pcb.with_suffix('.kicad_pro')                 # obrysy złączy przycięte celowo -> bez ostrzeżeń o bibliotece
    if pro.exists():
        pro.write_text(pro.read_text().replace('"lib_footprint_mismatch": "warning"', '"lib_footprint_mismatch": "ignore"'))
    print(f'{pcb.name}: bez zmian {kept}, przesunięte {moved} (w tym zmniejszone {shrunk}), '
          f'ukryte {hidden}, fragmenty obrysów poza płytką -> Fab {removed}, przerwane linie sekcji {cut}')


if __name__ == '__main__':
    args = sys.argv[1:]
    mn = float(args[args.index('--min') + 1]) if '--min' in args else 0.8
    main(Path(args[0]).resolve(), mn)
    sys.stdout.flush()
    os._exit(0)
