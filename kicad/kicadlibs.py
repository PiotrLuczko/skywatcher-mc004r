"""Location of the KiCad 9 libraries (footprints, symbols) used by the generators, and the environment of kicad-cli.

Order: the KICAD9_FOOTPRINT_DIR / KICAD9_SYMBOL_DIR variables, then /usr/share/kicad (if those are version 9
libraries), finally ~/opt/kicad9-libs (the kicad-footprints and kicad-symbols 9.x packages unpacked without installing:
`apt-get download kicad-footprints kicad-symbols; dpkg -x <file>.deb ~/opt/kicad9-libs`).
Version 7.x libraries (left behind after updating the program from the Mint/Ubuntu repository) do NOT work: different fields and
3D model paths. System-wide fix: `sudo apt install kicad-footprints kicad-symbols kicad-templates`.
The variables are also set for kicad-cli (ERC/DRC compare the parts against the same libraries).
"""
import os
from pathlib import Path

LOCAL = Path.home() / 'opt' / 'kicad9-libs' / 'usr' / 'share' / 'kicad'
SYSTEM = Path('/usr/share/kicad')


def _is_v9(root):
    probe = root / 'footprints' / 'Resistor_SMD.pretty' / 'R_0805_2012Metric.kicad_mod'
    if not probe.exists():
        return False
    head = probe.read_text()[:300]
    i = head.find('(version ')
    return i >= 0 and head[i + 9:i + 13] >= '2024'


def _root():
    for root in (SYSTEM, LOCAL):
        if _is_v9(root):
            return root
    raise SystemExit('No KiCad 9 libraries (footprints/symbols). Install: sudo apt install kicad-footprints '
                     'kicad-symbols  or unpack the packages to ~/opt/kicad9-libs (see kicadlibs.py).')


FPDIR = Path(os.environ['KICAD9_FOOTPRINT_DIR']) if os.environ.get('KICAD9_FOOTPRINT_DIR') else _root() / 'footprints'
SYMDIR = Path(os.environ['KICAD9_SYMBOL_DIR']) if os.environ.get('KICAD9_SYMBOL_DIR') else _root() / 'symbols'
os.environ['KICAD9_FOOTPRINT_DIR'] = str(FPDIR)
os.environ['KICAD9_SYMBOL_DIR'] = str(SYMDIR)
# kicad-cli writes reports in the system language; the committed reports and verify.py expect English
os.environ['LANG'] = 'en_US.UTF-8'
os.environ['LANGUAGE'] = 'en'
