#!/usr/bin/env python3
"""Board production files (a library for orders.py): Gerbers + drill files in a ZIP and a 1:1 print.

Origin in all files = bottom left corner of the board (aux origin), the same as in the position files (CPL).
  gerber_zip(pcb, dest)  -> dest/<name>_gerber.zip
  print_1to1(pcb)       -> <project>/render/<name>_print_1to1.pdf (outline, holes, part outlines; for a test fit)
  assembly_pdf(pcb, dest) -> dest/<name>_assembly_top.pdf, _bottom.pdf (assembly drawing: references + polarity)
  render(pcb, prefix)    -> <project>/render/<prefix>_top.png, _bottom.png (3D preview)
  centroid(fp, bb)       -> part centre for the position file (through-hole: centre of the pads, not pin 1)
"""
import shutil, subprocess, tempfile, zipfile
from pathlib import Path
import kicadlibs            # KiCad 9 libraries for kicad-cli too


def run(*a):
    r = subprocess.run(['kicad-cli', *a], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f'kicad-cli {a[:3]}: {r.stderr[-400:]}')


def gerber_zip(pcb: Path, dest: Path) -> Path:
    dest.mkdir(parents=True, exist_ok=True)
    out = dest / f'{pcb.stem}_gerber.zip'
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        inner = 'In1.Cu,In2.Cu,' if '"In1.Cu" signal' in pcb.read_text() else ''
        run('pcb', 'export', 'gerbers', '-o', str(tmp) + '/', '--layers',
            f'F.Cu,{inner}B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts',
            '--subtract-soldermask', '--use-drill-file-origin', str(pcb))
        run('pcb', 'export', 'drill', '--format', 'excellon', '--excellon-separate-th', '--generate-map',
            '--drill-origin', 'plot', '--map-format', 'gerberx2', '-o', str(tmp) + '/', str(pcb))
        with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
            for f in sorted(tmp.iterdir()):
                z.write(f, f.name)
    return out


def print_1to1(pcb: Path) -> Path:
    out = pcb.parent / 'render' / f'{pcb.stem}_print_1to1.pdf'
    out.parent.mkdir(exist_ok=True)
    run('pcb', 'export', 'pdf', '--layers', 'Edge.Cuts,F.Fab,B.Fab,F.Courtyard,B.Courtyard', '--mode-single',
        '--include-border-title', '-o', str(out), str(pcb))
    return out


def assembly_pdf(pcb: Path, dest: Path):
    """Assembly drawing for the factory: Fab layer (outlines, references, pin 1 / cathode), pad outlines, board outline;
    scale 1:1, a vector file (zoom in on screen).
    Needed because on a small SMD board most references do not fit on the silkscreen. The bottom is mirrored
    (viewed from the bottom side). Unpopulated pads (DNP) are crossed out."""
    out = []
    for side, layers, mirror in (('top', 'F.Fab,Edge.Cuts', []), ('bottom', 'B.Fab,Edge.Cuts', ['--mirror'])):
        f = dest / f'{pcb.stem}_assembly_{side}.pdf'
        run('pcb', 'export', 'pdf', '--layers', layers, '--mode-single', '--black-and-white', '--exclude-value',
            '--sketch-pads-on-fab-layers', '--crossout-DNP-footprints-on-fab-layers', *mirror, '-o', str(f), str(pcb))
        out.append(f)
    return out


def render(pcb: Path, prefix: str):
    d = pcb.parent / 'render'
    d.mkdir(exist_ok=True)
    for side in ('top', 'bottom'):
        run('pcb', 'render', '--side', side, '--width', '1600', '--height', '1400', '--quality', 'basic',
            '-o', str(d / f'{prefix}_{side}.png'), str(pcb))


def centroid(fp, bb):
    """(x, y) in mm from the bottom left corner of the board. SMD: the footprint anchor (= centre in the KiCad libraries);
    through-hole (connectors): centre of the rectangle around the pads, because the anchor is usually pin 1."""
    import pcbnew
    p = fp.GetPosition()
    pads = [q for q in fp.Pads() if q.GetAttribute() == pcbnew.PAD_ATTRIB_PTH]
    if pads:
        xs = [q.GetPosition().x for q in pads]; ys = [q.GetPosition().y for q in pads]
        p = pcbnew.VECTOR2I((min(xs) + max(xs)) // 2, (min(ys) + max(ys)) // 2)
    return pcbnew.ToMM(p.x - bb.GetLeft()), pcbnew.ToMM(bb.GetBottom() - p.y)
