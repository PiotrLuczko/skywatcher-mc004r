# Co gdzie wgrać

Jedno zamówienie: `pcbway/smd_4layer/` (płytka SMD, 4 warstwy, 63,8 x 53,3 mm; PCBWay, pełny montaż po obu
stronach, kupują wszystkie części, także listwę ICSP J6).

| Plik | Na stronie |
|---|---|
| `*_gerber.zip` | płytka: „Upload Gerber” |
| `*_BOM.csv` | montaż: „BOM” |
| `*_CPL.csv` | montaż: „Centroid” / „Pick & Place” |
| `*_assembly_top.pdf`, `*_assembly_bottom.pdf` | montaż: dołączyć jako rysunek montażowy (oznaczenia i biegunowość elementów) |
| `ASSEMBLY_NOTES.txt` | wkleić w pole uwag montażu |
| `ZAMOWIENIE.md` | instrukcja krok po kroku (nie wgrywać) |
| `MC004d.hex` | firmware PIC (programujesz sam PICkitem przez J6) |
| `preview/` | rendery 3D, tylko do obejrzenia (nie wgrywać) |

Punkt zerowy w Gerberach i plikach CPL: lewy dolny róg płytki.
Folder generuje `kicad/zamowienia.py`; ręczne zmiany zostaną nadpisane.
