# Pomiary oryginalnej płytki MC004 (suwmiarka + zdjęcia, 2026-12-12)

English version: [ORIGINAL_MEASUREMENTS.md](ORIGINAL_MEASUREMENTS.md)

Zastępuje pomiar z linijką z 2026-11-19. Tamten podawał położenie gniazd z ich **górnych** krawędzi, ok. 17 mm nad
płytką, więc perspektywa odsunęła je na zewnątrz (RJ12 o ok. 2 mm), a obrys wyszedł o ok. 1 mm za mały.

## Suwmiarka (`photos/dimensions/`)

| Zdjęcie | Co | Wartość |
|---|---|---|
| IMG_9718 | szerokość płytki | 63,81 mm |
| IMG_9719 | wysokość płytki | 53,34 mm |
| IMG_9717 | krawędź płytki (strona Axis_IR) → bok RJ12 | 9,64 mm |
| IMG_9712 | szerokość RJ12 | 13,78 mm |
| IMG_9713 | RJ45 + RJ12 razem | 28,66 mm (ze zdjęć i rysunków gniazd ok. 29,5) |
| IMG_9714 | szerokość gniazda DC | 8,94 mm |
| IMG_9715 | otwór gniazda DC (odczyt zdjęcia niejednoznaczny) | 6,14 mm |
| IMG_9716 | wysokość gniazd RJ nad laminatem | 17,00 mm |

## Położenie elementów

Zdjęcia IMG_1088, IMG_1094 (strona lutów, spoza repozytorium) i `photos/Photos-1-001/IMG_9617` (puste pola RJ12)
wyprostowane do obrysu
63,81 × 53,34 mm. Mierzone są pola i otwory w płaszczyźnie płytki, więc wysokość gniazd nie zniekształca wyniku.
Kontrola skali: SOIC 1,28 mm (powinno być 1,27), JST-PH 2,01 (2,00), RJ 2,54–2,57 (2,54). Dokładność ok. ±0,3 mm.

Widok od strony układów scalonych, gniazda na dolnej krawędzi:

| Co | Wartość |
|---|---|
| Otwory montażowe | 4 × 3,2 mm, rozstaw **55,9 × 45,6 mm** (do potwierdzenia suwmiarką) |
| Gniazdo DC (oś) | 15,0 mm od lewej krawędzi, 4,2 mm od dolnej |
| RJ45 (środek) | 31,95 mm od lewej krawędzi |
| RJ12 (środek) | 47,0 mm od lewej (z suwmiarki 47,3; przyjęto 47,15) |
| Kołki gniazd RJ | 6,5 mm od dolnej krawędzi; obudowy równo z krawędzią |
| MOTOR (środek) | górna krawędź, 17,2 mm od lewej |
| PWR_SW (środek) | lewa krawędź, 37,5 mm od górnej |
| Motor_IR (środek) | prawa krawędź, 13,4 mm od górnej |
| Axis_IR (środek) | prawa krawędź, 28,45 mm od górnej |

**Brakuje:** wysokości gniazda DC nad laminatem.

## Złącza kabli

- **JST-PH, raster 2,0 mm** (nie XH 2,5 mm!), w wersji kątowej (S…B-PH), od strony gniazd (spód).
- Motor_IR i Axis_IR: 4 piny. MOTOR: **3 piny** (pin 1 = kwadratowy pad). PWR_SW: 2 piny.

## Druga płytka (oś AZ, IMG_9617/9618)

Ten sam PCB MC004: obsadzone tylko gniazdo RJ45 (J1); gniazda HC i DC oraz złącze PWR_SW nieobsadzone.
