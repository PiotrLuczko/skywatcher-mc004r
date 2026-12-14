"""Położenie bibliotek KiCad 9 (footprinty, symbole) używanych przez generatory.

Kolejność: zmienne KICAD9_FOOTPRINT_DIR / KICAD9_SYMBOL_DIR, potem /usr/share/kicad (jeśli to biblioteki
w wersji 9), na końcu ~/opt/kicad9-libs (pakiety kicad-footprints i kicad-symbols 9.x rozpakowane bez instalacji:
`apt-get download kicad-footprints kicad-symbols; dpkg -x <plik>.deb ~/opt/kicad9-libs`).
Biblioteki 7.x (zostają po aktualizacji programu z repozytorium Minta/Ubuntu) NIE nadają się: inne pola i ścieżki
modeli 3D. Naprawa systemowa: `sudo apt install kicad-footprints kicad-symbols kicad-templates`.
Zmienne są też ustawiane dla kicad-cli (ERC/DRC porównują elementy z tymi samymi bibliotekami).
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
    raise SystemExit('Brak bibliotek KiCad 9 (footprinty/symbole). Zainstaluj: sudo apt install kicad-footprints '
                     'kicad-symbols  albo rozpakuj pakiety do ~/opt/kicad9-libs (opis w kicadlibs.py).')


FPDIR = Path(os.environ['KICAD9_FOOTPRINT_DIR']) if os.environ.get('KICAD9_FOOTPRINT_DIR') else _root() / 'footprints'
SYMDIR = Path(os.environ['KICAD9_SYMBOL_DIR']) if os.environ.get('KICAD9_SYMBOL_DIR') else _root() / 'symbols'
os.environ['KICAD9_FOOTPRINT_DIR'] = str(FPDIR)
os.environ['KICAD9_SYMBOL_DIR'] = str(SYMDIR)
