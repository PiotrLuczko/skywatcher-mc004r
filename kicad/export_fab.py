#!/usr/bin/env python3
"""Pliki produkcyjne płytki (biblioteka dla zamowienia.py): Gerbery + wiercenia w ZIP oraz wydruk 1:1.

Punkt zerowy we wszystkich plikach = lewy dolny róg płytki (aux origin), tak samo jak w plikach pozycji (CPL).
  gerber_zip(pcb, dest)  -> dest/<nazwa>_gerber.zip
  wydruk_1do1(pcb)       -> <projekt>/render/<nazwa>_wydruk_1do1.pdf (obrys, otwory, obrysy elementów; do przymiarki)
  assembly_pdf(pcb, dest) -> dest/<nazwa>_assembly_top.pdf, _bottom.pdf (rysunek montażowy: oznaczenia + biegunowość)
  render(pcb, prefix)    -> <projekt>/render/<prefix>_gora.png, _spod.png (podgląd 3D)
  centroid(fp, bb)       -> środek elementu do pliku pozycji (przewlekane: środek pól, nie pin 1)
"""
import shutil, subprocess, tempfile, zipfile
from pathlib import Path
import kicadlibs            # biblioteki KiCad 9 także dla kicad-cli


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


def wydruk_1do1(pcb: Path) -> Path:
    out = pcb.parent / 'render' / f'{pcb.stem}_wydruk_1do1.pdf'
    out.parent.mkdir(exist_ok=True)
    run('pcb', 'export', 'pdf', '--layers', 'Edge.Cuts,F.Fab,B.Fab,F.Courtyard,B.Courtyard', '--mode-single',
        '--include-border-title', '-o', str(out), str(pcb))
    return out


def assembly_pdf(pcb: Path, dest: Path):
    """Rysunek montażowy dla fabryki: warstwa Fab (obrysy, oznaczenia, pin 1 / katoda), zarysy pól, obrys płytki;
    skala 1:1, plik wektorowy (powiększać na ekranie).
    Potrzebny, bo na małej płytce SMD większość oznaczeń nie mieści się na nadruku. Spód w odbiciu lustrzanym
    (widok od strony spodu). Pola nieobsadzone (DNP) są przekreślone."""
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
    for side, name in (('top', 'gora'), ('bottom', 'spod')):
        run('pcb', 'render', '--side', side, '--width', '1600', '--height', '1400', '--quality', 'basic',
            '-o', str(d / f'{prefix}_{name}.png'), str(pcb))


def centroid(fp, bb):
    """(x, y) w mm od lewego dolnego rogu płytki. SMD: punkt bazowy footprintu (= środek w bibliotekach KiCad);
    przewlekane (złącza): środek prostokąta obejmującego pola, bo punkt bazowy to zwykle pin 1."""
    import pcbnew
    p = fp.GetPosition()
    pads = [q for q in fp.Pads() if q.GetAttribute() == pcbnew.PAD_ATTRIB_PTH]
    if pads:
        xs = [q.GetPosition().x for q in pads]; ys = [q.GetPosition().y for q in pads]
        p = pcbnew.VECTOR2I((min(xs) + max(xs)) // 2, (min(ys) + max(ys)) // 2)
    return pcbnew.ToMM(p.x - bb.GetLeft()), pcbnew.ToMM(bb.GetBottom() - p.y)
