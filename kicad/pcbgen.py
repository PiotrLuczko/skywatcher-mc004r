"""Library for generating the MC004-R boards (KiCad 9, pcbnew).

build(cfg) creates the .kicad_pcb file: outline, holes, footprints with nets, placement (fixed positions +
automatic next to the pins a part connects to), labels on the silkscreen, a no-track strip at the edges. Coordinates in mm from the top left corner of the board, y axis down.
"""
import json, math, re, uuid
from pathlib import Path
import pcbnew
from pcbnew import FromMM, ToMM, VECTOR2I

from kicadlibs import FPDIR
OX, OY = 100.0, 60.0                 # board position on the sheet
# landscape sheets the board may be drawn on, smallest first: (name, width, height) in mm
SHEETS = (('A4', 297.0, 210.0), ('A3', 420.0, 297.0), ('A2', 594.0, 420.0))
SHEET_MARGIN = 10.0


def mm(v):
    return FromMM(v)


def fp_load(fpid):
    lib, name = fpid.split(':')
    local = Path(__file__).parent / 'lib' / f'{lib}.pretty'          # the project's own library (MC004R)
    fp = pcbnew.FootprintLoad(str(local if local.exists() else FPDIR / f'{lib}.pretty'), name)
    if fp is None:
        raise SystemExit(f'no footprint {fpid}')
    for p in fp.Pads():                      # the library PJ012 jack has its peg holes on the silkscreen layer too
        ls = p.GetLayerSet()
        if ls.Contains(pcbnew.F_SilkS) or ls.Contains(pcbnew.B_SilkS):
            ls.RemoveLayer(pcbnew.F_SilkS); ls.RemoveLayer(pcbnew.B_SilkS); p.SetLayerSet(ls)
    fix_3d_model(fp)
    return fp


LOCAL_3D = Path(__file__).parent / 'lib' / '3d'
# Boards live in kicad/mc004r/<variant>/; a path relative to the project keeps the 3D view working in any clone.
LOCAL_3D_IN_BOARD = '${KIPRJMOD}/../../lib/3d'


def fix_3d_model(fp):
    """When the KiCad library has no 3D model (e.g. Amphenol RJ jacks), use a simple model from lib/3d/."""
    name = fp.GetFPID().GetLibItemName().wx_str()
    local = LOCAL_3D / f'{name}.wrl'
    if not local.exists():
        return False
    fp.Models().clear()
    m = pcbnew.FP_3DMODEL()
    m.m_Filename = f'{LOCAL_3D_IN_BOARD}/{local.name}'
    fp.Add3DModel(m)
    return True


def crt_bbox(fp):
    layer = pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd
    b = fp.GetCourtyard(layer).BBox()
    if b.GetWidth() == 0:
        b = fp.GetBoundingBox(False)
    return (ToMM(b.GetX()) - OX, ToMM(b.GetY()) - OY, ToMM(b.GetRight()) - OX, ToMM(b.GetBottom()) - OY)


def place_center(fp, cx, cy, rot, side='F'):
    fp.SetPosition(VECTOR2I(mm(OX), mm(OY)))
    if side == 'B' and not fp.IsFlipped():
        fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    fp.SetOrientationDegrees(rot)
    x0, y0, x1, y1 = crt_bbox(fp)
    fp.Move(VECTOR2I(mm(cx - (x0 + x1) / 2), mm(cy - (y0 + y1) / 2)))


def pad_xy(fp, num):
    for p in fp.Pads():
        if p.GetNumber() == num:
            return ToMM(p.GetPosition().x) - OX, ToMM(p.GetPosition().y) - OY
    return None


def overlaps(a, b, gap):
    return a[0] < b[2] + gap and b[0] < a[2] + gap and a[1] < b[3] + gap and b[1] < a[3] + gap


def respects_reserved_area(rect, ref, reserved_area):
    """reserved_area = (rectangle, references): these parts go inside the rectangle, all the others stay out of it."""
    if reserved_area is None:
        return True
    (x0, y0, x1, y1), references = reserved_area
    if ref in references:
        return x0 <= rect[0] and y0 <= rect[1] and rect[2] <= x1 and rect[3] <= y1
    return not overlaps(rect, (x0, y0, x1, y1), 0.0)


def add_segment(board, layer, x0, y0, x1, y1, w):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(VECTOR2I(mm(OX + x0), mm(OY + y0))); s.SetEnd(VECTOR2I(mm(OX + x1), mm(OY + y1)))
    s.SetLayer(layer); s.SetWidth(mm(w)); board.Add(s)


LABEL_SIZE, LABEL_GAP = 1.0, 0.3       # function label of a part (e.g. a diagnostic LED): mm, under the part


def add_text(board, layer, text, x, y, size=1.5, thick=0.25, hjust='left', vjust='top', mirror=False):
    t = pcbnew.PCB_TEXT(board); t.SetText(text); t.SetLayer(layer)
    t.SetTextSize(VECTOR2I(mm(size), mm(size))); t.SetTextThickness(mm(thick))
    t.SetHorizJustify({'left': pcbnew.GR_TEXT_H_ALIGN_LEFT, 'center': pcbnew.GR_TEXT_H_ALIGN_CENTER,
                       'right': pcbnew.GR_TEXT_H_ALIGN_RIGHT}[hjust])
    t.SetVertJustify({'top': pcbnew.GR_TEXT_V_ALIGN_TOP, 'center': pcbnew.GR_TEXT_V_ALIGN_CENTER,
                      'bottom': pcbnew.GR_TEXT_V_ALIGN_BOTTOM}[vjust])
    if mirror:
        t.SetMirrored(True)
    t.SetPosition(VECTOR2I(mm(OX + x), mm(OY + y))); board.Add(t)


def build(cfg):
    BW, BH = cfg['BW'], cfg['BH']
    parts = cfg['parts']
    gap = cfg.get('gap', 2.0)
    big_nets = set(cfg.get('big_nets', ['GND', 'VCC', 'D12V', 'VMOT']))
    labels = cfg.get('labels', {})
    def lbl_extra(ref):                # room under the part for a label (not for tiny pads such as TPs)
        return 3.0 if ref in labels and not ref.startswith(tuple(cfg.get('labels_no_space', ('~',)))) else 0.0
    board = pcbnew.BOARD()
    nlayers = cfg.get('layers', 2)
    board.SetCopperLayerCount(nlayers)
    cu_layers = [pcbnew.F_Cu, pcbnew.B_Cu] + ([pcbnew.In1_Cu, pcbnew.In2_Cu] if nlayers == 4 else [])

    outline = cfg.get('outline') or [(0, 0), (BW, 0), (BW, BH), (0, BH)]
    for (x0, y0), (x1, y1) in zip(outline, outline[1:] + outline[:1]):
        add_segment(board, pcbnew.Edge_Cuts, x0, y0, x1, y1, 0.1)
    cutouts = cfg.get('cutouts', [])          # rectangles outside the board (e.g. a cut-out above the fuse)

    nets = {}
    def net(name):
        if name not in nets:
            n = pcbnew.NETINFO_ITEM(board, name); board.Add(n); nets[name] = n
        return nets[name]

    project = cfg['project']
    sch_uuid = lambda ref: str(uuid.uuid5(uuid.NAMESPACE_URL, f'{project}/{ref}/1'))
    fps, byref = {}, {p['ref']: p for p in parts}
    for part in parts:
        fp = fp_load(part['fp'])
        fp.SetReference(part['ref']); fp.SetValue(part['value']); fp.SetFPIDAsString(part['fp'])
        fp.SetDNP(part.get('dnp', False))
        if 'TestPoint' in part['fp']:              # a test point is just a pad: no reference on the assembly drawing
            for it in list(fp.GraphicalItems()):
                if it.GetLayer() in (pcbnew.F_Fab, pcbnew.B_Fab) and isinstance(it, pcbnew.PCB_TEXT):
                    fp.Remove(it)
        fp.SetPath(pcbnew.KIID_PATH('/' + sch_uuid(part['ref'])))
        board.Add(fp)
        for p in fp.Pads():
            n = part['pins'].get(p.GetNumber())
            if n:
                p.SetNet(net(n))
        fps[part['ref']] = fp

    occupied = {'F': [], 'B': []}
    def occupy(fp, extra=0.0):
        side = 'B' if fp.IsFlipped() else 'F'
        x0, y0, x1, y1 = crt_bbox(fp)
        occupied[side].append((fp.GetReference(), (x0, y0, x1, y1 + extra)))
        if any(p.HasHole() for p in fp.Pads()):      # through-hole: the pads block the other side too
            xs = [ToMM(p.GetPosition().x) - OX for p in fp.Pads()]
            ys = [ToMM(p.GetPosition().y) - OY for p in fp.Pads()]
            other = 'F' if side == 'B' else 'B'
            occupied[other].append((fp.GetReference(), (min(xs) - 1.8, min(ys) - 1.8, max(xs) + 1.8, max(ys) + 1.8)))

    for i, (hx, hy) in enumerate(cfg.get('holes', [])):
        fps[f'H{i+1}'].SetPosition(VECTOR2I(mm(OX + hx), mm(OY + hy)))
        k = cfg.get('hole_keepout', 4.5)
        for side in 'FB':
            occupied[side].append((f'H{i+1}', (hx - k, hy - k, hx + k, hy + k)))

    # jacks on the bottom, the courtyard's bottom edge at the given y; the jack opening faces outwards (+y)
    for ref, (cx, bottom) in cfg.get('jacks', {}).items():
        fp = fps[ref]; best = None
        for rot in (0, 90, 180, 270):
            place_center(fp, 0, 0, rot, 'B')
            x0, y0, x1, y1 = crt_bbox(fp)
            pcy = sum(pad_xy(fp, p.GetNumber())[1] for p in fp.Pads()) / len(fp.Pads())
            score = (y1 - pcy) - (pcy - y0)
            if best is None or score > best[0]:
                best = (score, rot)
        place_center(fp, 0, 0, best[1], 'B')
        x0, y0, x1, y1 = crt_bbox(fp)
        place_center(fp, cx, bottom - (y1 - y0) / 2, best[1], 'B')
        occupy(fp)

    placed = {f'H{i+1}' for i in range(len(cfg.get('holes', [])))} | set(cfg.get('jacks', {}))
    for ref, (hx, hy) in cfg.get('extra_holes', {}).items():
        fps[ref].SetPosition(VECTOR2I(mm(OX + hx), mm(OY + hy))); placed.add(ref)
        k = cfg.get('hole_keepout', 4.5)
        for side in 'FB':
            occupied[side].append((ref, (hx - k, hy - k, hx + k, hy + k)))
    for c in cutouts:
        for side in 'FB':
            occupied[side].append(('cutout', c))
    for c in cfg.get('keepout_rects', []):    # free space for cable plugs etc.
        occupied['F'].append(('keepout', c))
    # part placed so that the centre of its pads is at the given point (e.g. a right-angle connector at the edge)
    for ref, (px, py, rot, side) in cfg.get('fixed_padc', {}).items():
        fp = fps[ref]
        fp.SetPosition(VECTOR2I(mm(OX), mm(OY)))
        if side == 'B' and not fp.IsFlipped():
            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        fp.SetOrientationDegrees(rot)
        pads = [pad_xy(fp, p.GetNumber()) for p in fp.Pads() if p.HasHole()] or \
               [pad_xy(fp, p.GetNumber()) for p in fp.Pads()]
        cx = sum(q[0] for q in pads) / len(pads); cy = sum(q[1] for q in pads) / len(pads)
        fp.Move(VECTOR2I(mm(px - cx), mm(py - cy)))
        occupy(fp); placed.add(ref)
    # part placed so that its pin 1 is at the given point (e.g. a header between boards)
    for ref, (px, py, rot, side) in cfg.get('fixed_pad1', {}).items():
        fp = fps[ref]
        fp.SetPosition(VECTOR2I(mm(OX), mm(OY)))
        if side == 'B' and not fp.IsFlipped():
            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        fp.SetOrientationDegrees(rot)
        x1, y1 = pad_xy(fp, '1')
        fp.Move(VECTOR2I(mm(px - x1), mm(py - y1)))
        occupy(fp); placed.add(ref)
    for ref, (cx, cy, rot, side) in cfg.get('fixed', {}).items():
        place_center(fps[ref], cx, cy, rot, side)
        r = crt_bbox(fps[ref])
        hit = [o for o, rr in occupied[side] if overlaps(r, rr, 0.0) and not o.startswith('lbl_')]
        if hit:
            print(f'WARNING: fixed-position part {ref} overlaps {hit}')
        occupy(fps[ref], lbl_extra(ref)); placed.add(ref)
    # heat-sinking pads (e.g. a DPAK tab): under them, on the other side and on the inner layers there is only
    # GND pour + vias (added by route.py finish) - no parts and no tracks
    thermal_rects = []
    for ref, pad, shrink in cfg.get('thermal_pads', []):
        fp = fps[ref]
        boxes = [p.GetBoundingBox() for p in fp.Pads() if p.GetNumber() == pad]
        x0 = min(ToMM(r.GetLeft()) for r in boxes) - OX + shrink; x1 = max(ToMM(r.GetRight()) for r in boxes) - OX - shrink
        y0 = min(ToMM(r.GetTop()) for r in boxes) - OY + shrink; y1 = max(ToMM(r.GetBottom()) for r in boxes) - OY - shrink
        thermal_rects.append((fp.IsFlipped(), (x0, y0, x1, y1)))
        occupied['F' if fp.IsFlipped() else 'B'].append(('thermal_' + ref, (x0, y0, x1, y1)))
    for ref, (cx, cy) in cfg.get('fixed_point', {}).items():
        place_center(fps[ref], cx, cy, 0, 'F')
        occupy(fps[ref], lbl_extra(ref)); placed.add(ref)

    em = cfg.get('edge_margin', 1.0)
    min_dist = cfg.get('min_dist', {})        # {ref: (other_ref, mm)}: e.g. PTCs away from the warm regulator
    reserved_area = cfg.get('reserved_area')  # (rectangle, references): e.g. the parts to rework along one edge
    def fits(rect, side='F', ref=None):
        if not respects_reserved_area(rect, ref, reserved_area):
            return False
        if ref in min_dist:
            other, dist = min_dist[ref]
            ox0, oy0, ox1, oy1 = crt_bbox(fps[other])
            dx = max(ox0 - rect[2], rect[0] - ox1, 0); dy = max(oy0 - rect[3], rect[1] - oy1, 0)
            if math.hypot(dx, dy) < dist:
                return False
        if rect[0] < em or rect[1] < em or rect[2] > BW - em or rect[3] > BH - em:
            return False
        if any(rect[0] < x1 and x0 < rect[2] and rect[1] < y1 and y0 < rect[3] for (x0, y0, x1, y1) in cutouts):
            return False
        return not any(overlaps(rect, r, gap) for _, r in occupied[side])

    def anchor_of(part):
        if part['ref'] in cfg.get('anchors', {}):
            r, pn = cfg['anchors'][part['ref']]
            if r in placed:
                return pad_xy(fps[r], pn)
            return None
        pts = []
        for n in set(part['pins'].values()):
            if not n or n in big_nets:
                continue
            for r in placed:
                for p in fps[r].Pads():
                    if p.GetNetname() == n:
                        pts.append((ToMM(p.GetPosition().x) - OX, ToMM(p.GetPosition().y) - OY))
        if not pts:
            return None
        return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)

    todo = [p for p in parts if p['ref'] not in placed]
    unplaced = []
    for _ in range(12):
        rest = []
        for part in todo:
            a = anchor_of(part)
            if a is None:
                rest.append(part); continue
            fp = fps[part['ref']]
            extra = lbl_extra(part['ref'])
            dims = {}
            for rot in (0, 90):
                place_center(fp, 0, 0, rot, 'F')
                x0, y0, x1, y1 = crt_bbox(fp)
                dims[rot] = (x1 - x0, y1 - y0)
            smd_only = not any(p.HasHole() for p in fp.Pads())
            sides = ['F', 'B'] if (cfg.get('allow_bottom') and smd_only) else ['F']
            if part['ref'] in cfg.get('bottom_only', ()):     # e.g. headers: the jack side surely has room for the height
                sides = ['B']
            cands = sorted(((x * 0.5 - a[0]) ** 2 + (y * 0.5 - a[1]) ** 2, x * 0.5, y * 0.5)
                           for y in range(int(BH * 2) + 1) for x in range(int(BW * 2) + 1))
            done = False
            def try_place(cands, sides=sides, reach=None):
                for side in sides:
                    for d2, cx, cy in cands:
                        if reach is not None and d2 > reach * reach:
                            break
                        for rot in (0, 90):
                            w, h = dims[rot]
                            r = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2 + extra)
                            if fits(r, side, part['ref']) and \
                                    (smd_only or fits(r, 'F' if side == 'B' else 'B', part['ref'])):   # through-hole: both sides
                                place_center(fp, cx, cy, rot, side); occupy(fp, extra)
                                placed.add(part['ref'])
                                return True
                return False
            reach = cfg.get('reach')                    # first the top nearby, then the bottom nearby, then further away
            if part['ref'] in cfg.get('top_first', ()) and 'B' in sides:
                done = try_place(cands, ['F']) or try_place(cands, ['B'])
            elif reach and len(sides) > 1:
                done = try_place(cands, ['F'], reach) or try_place(cands, ['B'], reach) or try_place(cands)
            else:
                done = try_place(cands)
            if not done:
                unplaced.append(part['ref'])
        todo = rest
        if not todo:
            break
    unplaced += [p['ref'] for p in todo]

    # function labels (e.g. of the diagnostic LEDs) under the part
    for ref, text in labels.items():               # text on the same side of the board as the part
        x0, y0, x1, y1 = crt_bbox(fps[ref])
        bottom = fps[ref].IsFlipped()
        # above the part when there is no board under it (a jack at the edge)
        y, vjust = (y1 + LABEL_GAP, 'top') if y1 + LABEL_GAP + LABEL_SIZE <= BH else (y0 - LABEL_GAP, 'bottom')
        add_text(board, pcbnew.B_SilkS if bottom else pcbnew.F_SilkS, text, (x0 + x1) / 2, y, LABEL_SIZE, 0.15,
                 'center', vjust, mirror=bottom)
    for (text, x, y, size, side) in cfg.get('texts', []):
        layer = pcbnew.F_SilkS if side == 'F' else pcbnew.B_SilkS
        add_text(board, layer, text, x, y, size, max(0.15, size / 7), 'center', 'center', mirror=(side == 'B'))

    # a 0.8 mm strip at the edges without tracks (the autorouter respects it)
    kw = cfg.get('edge_keepout', 0.8)
    strips = [(0, 0, BW, kw), (0, BH - kw, BW, BH), (0, 0, kw, BH), (BW - kw, 0, BW, BH)]
    for (cx0, cy0, cx1, cy1) in cutouts:      # strip around a cut-out
        strips += [(cx0 - kw, cy0 - kw, cx1 + kw, cy0 + kw), (cx1 - kw, cy0 - kw, cx1 + kw, cy1 + kw)]
    for (x0, y0, x1, y1) in strips:
        z = pcbnew.ZONE(board); z.SetIsRuleArea(True)
        z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowCopperPour(False)
        z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
        ls = pcbnew.LSET()
        for L in cu_layers:
            ls.AddLayer(L)
        z.SetLayerSet(ls)
        o = z.Outline(); o.NewOutline()
        for (x, y) in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]:
            o.Append(mm(OX + x), mm(OY + y))
        board.Add(z)

    for flipped, (x0, y0, x1, y1) in thermal_rects:
        z = pcbnew.ZONE(board); z.SetIsRuleArea(True); z.SetZoneName('thermal')
        z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(False); z.SetDoNotAllowCopperPour(False)
        z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
        ls = pcbnew.LSET()
        for L in cu_layers:
            if L != (pcbnew.B_Cu if flipped else pcbnew.F_Cu):
                ls.AddLayer(L)
        z.SetLayerSet(ls)
        o = z.Outline(); o.NewOutline()
        for (x, y) in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]:
            o.Append(mm(OX + x), mm(OY + y))
        board.Add(z)
    # around the mounting holes: no tracks, vias or pour (screw head / metal standoff)
    hk = cfg.get('hole_copper_keepout', 3.8)
    for (hx, hy) in list(cfg.get('holes', [])) + list(cfg.get('extra_holes', {}).values()):
        z = pcbnew.ZONE(board); z.SetIsRuleArea(True)
        z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowCopperPour(True)
        z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
        ls = pcbnew.LSET()
        for L in cu_layers:
            ls.AddLayer(L)
        z.SetLayerSet(ls)
        o = z.Outline(); o.NewOutline()
        for k in range(16):
            a = 2 * math.pi * k / 16
            o.Append(mm(OX + hx + hk * math.cos(a)), mm(OY + hy + hk * math.sin(a)))
        board.Add(z)

    out = Path(cfg['out'])
    out.parent.mkdir(parents=True, exist_ok=True)
    board.SetFileName(str(out))
    pcbnew.SaveBoard(str(out), board)
    set_sheet(out, sheet_for(BW, BH))
    set_netclasses(out.with_suffix('.kicad_pro'), cfg.get('netclasses', {}), cfg.get('rules'))
    if 'close_pads' in cfg:
        out.with_suffix('.kicad_dru').write_text(close_pads_rule(*cfg['close_pads']))
    return unplaced


def sheet_for(board_width, board_height):
    """The smallest sheet that holds the board at (OX, OY) with a margin: the 1:1 print and the assembly drawings are
    plotted on the whole sheet, so a board sticking out of it is cut off."""
    return next(name for name, width, height in SHEETS
                if OX + board_width + SHEET_MARGIN <= width and OY + board_height + SHEET_MARGIN <= height)


def set_sheet(pcb, sheet):
    """In the saved file: pcbnew's Python binding does not expose the page settings."""
    text, count = re.subn(r'\(paper "[^"]*"\)', f'(paper "{sheet}")', pcb.read_text(), count=1)
    if count != 1:
        raise SystemExit(f'{pcb}: no (paper ...) entry to set')
    pcb.write_text(text)


def close_pads_rule(references, clearance):
    """Custom DRC rule (.kicad_dru text): the pads of each named part may be closer than their net classes allow, down
    to `clearance` mm. Their spacing is the part's own (a solder jumper's 0.3 mm gap, a 2 mm pitch capacitor), not a
    routing decision; every other part keeps the net class clearances."""
    inside_one_part = ' || '.join(f"(A.memberOfFootprint('{reference}') && B.memberOfFootprint('{reference}'))"
                                  for reference in references)
    return ('(version 1)\n(rule "pads of one part"\n'
            f'  (condition "A.Type == \'Pad\' && B.Type == \'Pad\' && ({inside_one_part})")\n'
            f'  (constraint clearance (min {clearance}mm)))\n')


def set_netclasses(pro, netclasses, rules=None):
    rules = rules or {}
    d = json.loads(pro.read_text()) if pro.exists() else {'meta': {'filename': pro.name, 'version': 3}}
    ns = d.setdefault('net_settings', {})
    default = {'name': 'Default', 'track_width': rules.get('track', 0.4), 'clearance': rules.get('clearance', 0.4),
               'via_diameter': rules.get('via', 0.9), 'via_drill': rules.get('via_drill', 0.45),
               'bus_width': 12, 'diff_pair_gap': 0.25, 'diff_pair_via_gap': 0.25, 'diff_pair_width': 0.2,
               'line_style': 0, 'microvia_diameter': 0.3, 'microvia_drill': 0.1, 'pcb_color': 'rgba(0, 0, 0, 0.000)',
               'priority': 2147483647, 'schematic_color': 'rgba(0, 0, 0, 0.000)', 'wire_width': 6}
    classes = [default]
    for name, spec in netclasses.items():       # (width, [nets]) or (width, [nets], (via, hole))
        w = spec[0]
        via = spec[2] if len(spec) > 2 else (rules.get('power_via', 1.2), rules.get('power_via_drill', 0.6))
        c = dict(default); c.update({'name': name, 'track_width': w, 'clearance': rules.get('power_clearance', 0.5),
                                     'via_diameter': via[0], 'via_drill': via[1], 'priority': 0})
        classes.append(c)
    ns['classes'] = classes
    ns.setdefault('meta', {'version': 4})
    ns['netclass_patterns'] = [{'netclass': name, 'pattern': n} for name, spec in netclasses.items() for n in spec[1]]
    bd = d.setdefault('board', {}).setdefault('design_settings', {}).setdefault('rules', {})
    bd.update({'min_copper_edge_clearance': 0.4, 'min_resolved_spokes': 1,
               'min_track_width': rules.get('min_track', 0.15), 'min_clearance': rules.get('min_clearance', 0.15),
               'min_hole_clearance': 0.25, 'min_hole_to_hole': 0.25, 'min_via_diameter': 0.5,
               'min_through_hole_diameter': 0.3, 'min_via_annular_width': 0.13})
    pro.write_text(json.dumps(d, indent=2))


NETCLASSES = {
    'Power': (1.0, ['PWR_IN', 'PWR_FUSED', 'PWR_RET2', 'PWR_RET3', '12V_F', '12V_P', '12V_SW', 'D12V', 'D12V_HC',
                    'D12V_J1', 'D12V_OUT', 'D12V_MOT', 'VMOT_F', 'VMOT', 'MOT_A', 'MOT_B', 'MOTOR_1', 'MOTOR_2',
                    'HC_12V', 'J1_12V', 'HC_GND', 'J1_GND', 'GND']),
    'Supply5V': (0.6, ['VCC', 'VCC_REG', 'VCC_MCU', 'VCC_ENCS', 'VCC_ENC', 'VCC_U5', 'VCC_U6', 'VCC_U7', 'VCC_U8']),
}
