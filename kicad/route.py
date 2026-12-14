#!/usr/bin/env python3
"""Helper for routing with Freerouting.

  python3 route.py prep   <file.kicad_pcb>   -> exports <file>.dsn (the autorouter input)
  python3 route.py auto   <file.kicad_pcb> [passes]  -> Freerouting (X.dsn -> X.ses), 40 passes by default
  python3 route.py finish <file.kicad_pcb>   -> imports <file>.ses, GND pours on all layers,
                                                solid connection of the heat-sinking pads (U1, U6), GND vias, DRC
"""
import math, subprocess, sys
from pathlib import Path
import pcbnew
import kicadlibs            # KiCad 9 libraries for kicad-cli too (DRC)
from repo_paths import make_paths_relative

FREEROUTING = Path.home() / 'opt/freerouting-app/freerouting-2.5.0-linux-x64/bin/freerouting'
DRC_MARGIN = 0.03
MIN_TRACK = 0.2            # narrower autorouter segments (necking at pads) are widened to this value
HEAT_PADS = {'U1': None, 'U6': None}    # parts whose GND pads carry heat: solid connection + vias
VIA, VIA_DRILL = 0.6, 0.3


def auto(pcb, passes=40, attempts=4):
    """Freerouting depends on the order of nets/pins in the .dsn file (PYTHONHASHSEED when generating the board).
    Repeat until it succeeds (at most `attempts` times), changing the seed on each new attempt."""
    import os, re
    here = Path(__file__).parent
    for k in range(attempts):
        if k > 0:
            env = dict(os.environ, PYTHONHASHSEED=str(k + 2))
            subprocess.run([sys.executable, 'board_smd.py'], cwd=here, env=env, check=True)
            subprocess.run([sys.executable, __file__, 'prep', str(pcb)], cwd=here, env=env, check=True)
        r = subprocess.run([str(FREEROUTING), '--gui.enabled=false', '-de', str(pcb.with_suffix('.dsn')),
                            '-do', str(pcb.with_suffix('.ses')), '-mp', str(passes)], capture_output=True, text=True)
        m = re.findall(r'final score: [\d.]+ \((\d+) unrouted', r.stdout + r.stderr)
        left = int(m[-1]) if m else -1
        print(f'Freerouting, attempt {k + 1}: unconnected {left if left >= 0 else "?"}', flush=True)
        if left == 0 and pcb.with_suffix('.ses').exists():
            return
    raise SystemExit('Freerouting did not route all connections (try again or change REACH / PWRW)')


def _seg_dist(px, py, x1, y1, x2, y2):
    l2 = (x2 - x1) ** 2 + (y2 - y1) ** 2
    u = 0 if l2 == 0 else max(0, min(1, ((px - x1) * (x2 - x1) + (py - y1) * (y2 - y1)) / l2))
    return math.hypot(x1 + u * (x2 - x1) - px, y1 + u * (y2 - y1) - py)


def _clear(b, x, y, rad, net, clr, skip=None):
    """Whether a circle of radius rad at (x, y) keeps the clearance clr from copper of other nets (tracks, vias, pads)."""
    T = pcbnew.ToMM
    for t in b.GetTracks():
        if t.GetNetCode() == net or t is skip:
            continue
        if t.GetClass() == 'PCB_VIA':
            if math.hypot(T(t.GetPosition().x) - x, T(t.GetPosition().y) - y) < rad + T(t.GetWidth(pcbnew.F_Cu)) / 2 + clr:
                return False
        elif _seg_dist(x, y, T(t.GetStart().x), T(t.GetStart().y), T(t.GetEnd().x), T(t.GetEnd().y)) < rad + T(t.GetWidth()) / 2 + clr:
            return False
    for p in b.GetPads():
        if p.GetNetCode() == net and p.IsOnCopperLayer():
            continue
        if not p.IsOnCopperLayer() and not p.HasHole():
            continue
        r = p.GetBoundingBox()
        dx = max(T(r.GetLeft()) - x, x - T(r.GetRight()), 0); dy = max(T(r.GetTop()) - y, y - T(r.GetBottom()), 0)
        if math.hypot(dx, dy) < rad + clr:
            return False
    return True


def add_gnd_vias(b, gnd, VIA_CLR, heat, step):
    """GND vias: dense under/next to the parts that get warm (HEAT_PADS), sparse (every 4 mm) on the rest of the board.
    A candidate is dropped when it is too close to a track, via or pad of another net, inside a solder pad
    (except the U1 tab), at the edge or in a copper keep-out zone."""
    T = pcbnew.ToMM
    bb = b.GetBoardEdgesBoundingBox()
    L, Tp, R, Bt = T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetRight()), T(bb.GetBottom())
    segs, vias, pads = [], [], []
    for t in b.GetTracks():
        if t.GetClass() == 'PCB_VIA':
            vias.append((T(t.GetPosition().x), T(t.GetPosition().y), T(t.GetWidth(pcbnew.F_Cu)) / 2, t.GetNetCode()))
        else:
            segs.append((T(t.GetStart().x), T(t.GetStart().y), T(t.GetEnd().x), T(t.GetEnd().y), T(t.GetWidth()) / 2,
                         t.GetNetCode()))
    heat_boxes = []
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if not p.IsOnCopperLayer() and not p.HasHole():   # paste-only openings (e.g. a DPAK tab)
                continue
            r = p.GetBoundingBox()
            g = 0.15 if not p.IsOnCopperLayer() else 0.0      # a hole without copper (jack peg): bigger clearance
            box = (T(r.GetLeft()) - g, T(r.GetTop()) - g, T(r.GetRight()) + g, T(r.GetBottom()) + g)
            tab = fp.GetReference() == 'U1' and p.GetNetCode() == gnd.GetNetCode()
            pads.append((box, p.GetNetCode(), tab))
        if heat and fp.GetReference() in HEAT_PADS:
            r = fp.GetBoundingBox(False)
            heat_boxes.append((T(r.GetLeft()), T(r.GetTop()), T(r.GetRight()), T(r.GetBottom())))
    keep = [z for z in b.Zones() if z.GetIsRuleArea() and z.GetZoneName() != 'thermal']
    rad = VIA / 2

    def free(x, y):
        if x < L + 1.0 or x > R - 1.0 or y < Tp + 1.0 or y > Bt - 1.0:
            return False
        pos = pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))
        if any(z.Outline().Contains(pos) or z.Outline().Distance(pos) < pcbnew.FromMM(rad + 0.1) for z in keep):
            return False
        for (x1, y1, x2, y2, hw, net) in segs:
            if net != gnd.GetNetCode() and _seg_dist(x, y, x1, y1, x2, y2) < rad + hw + VIA_CLR:
                return False
        for (vx, vy, vr, net) in vias:
            d = math.hypot(vx - x, vy - y)
            if d < rad + vr + (VIA_CLR if net != gnd.GetNetCode() else 0.3):
                return False
        for (box, net, tab) in pads:
            dx = max(box[0] - x, x - box[2], 0); dy = max(box[1] - y, y - box[3], 0)
            d = math.hypot(dx, dy)
            if tab:
                if 0 < d < rad + 0.1 or (d == 0 and min(x - box[0], box[2] - x, y - box[1], box[3] - y) < rad + 0.2):
                    return False                      # inside the U1 tab yes, but not at its edge
            elif d < rad + (VIA_CLR if net != gnd.GetNetCode() else 0.15):
                return False
        return True

    cands = []
    for (x0, y0, x1, y1) in heat_boxes:                 # dense 1.2 mm grid under/next to U1 and U6
        y = y0 - 1.5
        while y <= y1 + 1.5:
            x = x0 - 1.5
            while x <= x1 + 1.5:
                cands.append((x, y)); x += 1.2
            y += 1.2
    n_heat = 0; added = []
    for pass_no, pts in enumerate([cands, [(L + 2 + step * i, Tp + 2 + step * j) for i in range(int((R - L) / step)) for j in range(int((Bt - Tp) / step))]]):
        for (x, y) in pts:
            if free(x, y):
                v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
                v.SetWidth(pcbnew.F_Cu, pcbnew.FromMM(VIA)); v.SetDrill(pcbnew.FromMM(VIA_DRILL)); v.SetNet(gnd)
                v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
                b.Add(v); added.append(v); vias.append((x, y, rad, gnd.GetNetCode()))
                n_heat += pass_no == 0
    return added, n_heat


def prep(pcb):
    b = pcbnew.LoadBoard(str(pcb))
    for t in list(b.GetTracks()):          # a fresh start: no old tracks
        b.Remove(t)
    for z in list(b.Zones()):
        if not z.GetIsRuleArea():
            b.Remove(z)
    pcbnew.SaveBoard(str(pcb), b)
    ok = pcbnew.ExportSpecctraDSN(b, str(pcb.with_suffix('.dsn')))
    make_paths_relative(pcb.with_suffix('.dsn'))
    print('DSN:', ok, pcb.with_suffix('.dsn'))
    # the autorouter got the clearances from the net classes; the DRC check uses clearances DRC_MARGIN smaller, because Freerouting
    # rounds coordinates and necks tracks at pads (otherwise a few false violations of 0.005-0.02 mm)
    import json
    pro = pcb.with_suffix('.kicad_pro')
    d = json.loads(pro.read_text())
    for c in d['net_settings']['classes']:
        c['clearance'] = round(c['clearance'] - DRC_MARGIN, 3)
    pro.write_text(json.dumps(d, indent=2))


def clean(pcb):
    b = pcbnew.LoadBoard(str(pcb))
    tracks = list(b.GetTracks())                 # lists before deleting (otherwise pcbnew loses object types)
    zones = [z for z in b.Zones() if not z.GetIsRuleArea()]
    for z in zones:
        b.Remove(z)
    for t in tracks:
        b.Remove(t)
    pcbnew.SaveBoard(str(pcb), b)


def finish(pcb):
    b = pcbnew.LoadBoard(str(pcb))
    if b.GetTracks() or any(not z.GetIsRuleArea() for z in b.Zones()):
        # a repeated run: a separate process deletes the old tracks and pours (pcbnew crashes doing it in the same one)
        subprocess.run([sys.executable, __file__, 'clean', str(pcb)], check=True)
        b = pcbnew.LoadBoard(str(pcb))
    print('import SES:', pcbnew.ImportSpecctraSES(b, str(pcb.with_suffix('.ses'))))
    gnd = b.FindNet('GND')
    thin = 0
    for t in b.GetTracks():                      # autorouter necking below the minimum -> MIN_TRACK
        if t.GetClass() != 'PCB_VIA' and pcbnew.ToMM(t.GetWidth()) < MIN_TRACK - 1e-6:
            t.SetWidth(pcbnew.FromMM(MIN_TRACK)); thin += 1
    small = big = mid = 0
    for v in [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA']:
        w, d = pcbnew.ToMM(v.GetWidth(pcbnew.F_Cu)), pcbnew.ToMM(v.GetDrill())
        if d <= 0 or w - d < 0.3 - 1e-6:         # SES import: diameter from the default class, hole not set
            cls = v.GetNetClassName()            # (KiCad would take it from the net class: 0.6/0.4 or 0.6/0.5)
            x, y = pcbnew.ToMM(v.GetPosition().x), pcbnew.ToMM(v.GetPosition().y)
            if 'Power' in cls and _clear(b, x, y, 0.5, v.GetNetCode(), 0.2, v):
                v.SetWidth(pcbnew.F_Cu, pcbnew.FromMM(1.0)); v.SetDrill(pcbnew.FromMM(0.5)); big += 1
            elif 'Power' in cls and _clear(b, x, y, 0.4, v.GetNetCode(), 0.2, v):
                v.SetWidth(pcbnew.F_Cu, pcbnew.FromMM(0.8)); v.SetDrill(pcbnew.FromMM(0.4)); mid += 1
            else:
                v.SetDrill(pcbnew.FromMM(w - 0.3)); small += d > 0 or cls != 'Default'
    print(f'0.6 mm vias on power nets: {big} enlarged to 1.0/0.5, {mid} to 0.8/0.4, {small} with a 0.3 hole')
    for fp in b.GetFootprints():                 # heat-sinking GND pads: solid connection to the pour
        if fp.GetReference() in HEAT_PADS:
            for p in fp.Pads():
                if p.GetNetCode() == gnd.GetNetCode():
                    p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
    bb = b.GetBoardEdgesBoundingBox()
    layers = [pcbnew.F_Cu, pcbnew.B_Cu] + ([pcbnew.In1_Cu, pcbnew.In2_Cu] if b.GetCopperLayerCount() == 4 else [])
    for layer in layers:
        z = pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(gnd)
        o = z.Outline(); o.NewOutline()
        for x, y in [(bb.GetLeft(), bb.GetTop()), (bb.GetRight(), bb.GetTop()),
                     (bb.GetRight(), bb.GetBottom()), (bb.GetLeft(), bb.GetBottom())]:
            o.Append(x, y)
        z.SetLocalClearance(pcbnew.FromMM(0.5)); z.SetMinThickness(pcbnew.FromMM(0.3))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(pcbnew.FromMM(0.5)); z.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.6))
        b.Add(z)
    origin = pcbnew.VECTOR2I(bb.GetLeft(), bb.GetBottom())      # origin of the production files: bottom left corner
    b.GetDesignSettings().SetAuxOrigin(origin); b.GetDesignSettings().SetGridOrigin(origin)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    import json
    classes = json.loads(pcb.with_suffix('.kicad_pro').read_text())['net_settings']['classes']
    clr = max(c['clearance'] for c in classes) + 0.05
    smd = b.GetCopperLayerCount() == 4           # SMD board: dense grid at U1/U6 + every 4 mm; through-hole: every 10 mm
    added, n_heat = add_gnd_vias(b, gnd, clr, smd, 4 if smd else 10)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    zones = [z for z in b.Zones() if not z.GetIsRuleArea()]
    lonely = 0
    for v in added:                              # a via must join the pours on at least 2 layers
        n = sum(1 for z in zones if z.HitTestFilledArea(z.GetLayer(), v.GetPosition(), 0))
        if n < 2:
            b.Remove(v); lonely += 1
    if lonely:
        pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    print(f'widened segments: {thin}; GND vias added: {len(added) - lonely} (of which at U1/U6: {n_heat})')
    pcbnew.SaveBoard(str(pcb), b)
    tr = [t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK']
    vi = [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA']
    print(f'tracks: {len(tr)}, vias: {len(vi)}')
    rpt = pcb.with_name('drc.rpt')
    subprocess.run(['kicad-cli', 'pcb', 'drc', '--severity-all', '-o', str(rpt), str(pcb)], capture_output=True)
    txt = rpt.read_text()
    import re, collections
    errs = collections.Counter()
    for block in txt.split('\n['):
        m = re.match(r'\[?([a-z_]+)\]', block if block.startswith('[') else '[' + block)
        if m:
            errs[(m.group(1), 'error' if '; error' in block else 'warning')] += 1
    print([l for l in txt.splitlines() if l.startswith('** Found')])
    for (k, sev), n in sorted(errs.items()):
        print(f'  {sev:8s} {k}: {n}')


if __name__ == '__main__':
    import gc, os
    gc.disable()                      # deleted KiCad objects + Python's GC = memory error
    if sys.argv[1] == 'auto':
        auto(Path(sys.argv[2]).resolve(), int(sys.argv[3]) if len(sys.argv) > 3 else 40)
    else:
        {'prep': prep, 'finish': finish, 'clean': clean}[sys.argv[1]](Path(sys.argv[2]).resolve())
    sys.stdout.flush(); os._exit(0)
