# Zamówienie PCBWay: MC004-R SMD 4 warstwy (pełny montaż)

PCBWay kupuje wszystkie części z BOM (wg numerów producenta) i lutuje **wszystko**, także gniazda J2, J4, J5 i listwę
UART J7. Po otrzymaniu zostaje tylko programowanie PIC-a i sprawdzenie zworki J9 (piny 1-2 = ALT, 2-3 lub brak = AZ).

## Pliki
| Plik | Gdzie wgrać |
|---|---|
| `mc004r_smd4_gerber.zip` | PCB: „Upload Gerber File” |
| `mc004r_smd4_BOM.csv` | Assembly: „BOM file” |
| `mc004r_smd4_CPL.csv` | Assembly: „Centroid / Pick&Place file” |
| `mc004r_smd4_assembly_top.pdf`, `mc004r_smd4_assembly_bottom.pdf` | Assembly: dołączyć jako rysunek montażowy (albo wysłać mailem opiekunowi zamówienia) |
| `ASSEMBLY_NOTES.txt` | Assembly: pole „Notes / Remarks” (wkleić tekst) |
| `preview/` | rendery 3D, tylko do obejrzenia (nie wgrywać) |
| `MC004d.hex` | firmware; wgrywasz sam PICkitem przez J6 |

## Formularz PCB Assembly (pcbway.com -> PCB Assembly -> Quote Now)
| Pole | Wpisz |
|---|---|
| Service | **Turnkey** |
| Board type | Single pieces |
| Assembly side(s) | **Both sides** |
| Quantity | **2** |
| Number of Unique Parts | **48** |
| Number of SMD Parts | **146** |
| Number of BGA/QFP Parts | **0** |
| Number of Through-Hole Parts | **7** |

## Parametry płytki
Layers **4**, 63,8 x 53,3 mm, FR-4, **1,6 mm**, Surface finish **ENIG** (drobne nóżki SOIC),
Copper: **outer 1 oz, inner 1 oz** (warstwami wewnętrznymi płynie 12 V do 2 A; domyślne 0,5 oz to za mało),
Via process: **Tenting vias** (standardowe zakrycie maską, bez płatnego żywicowania VIPPO pod U1),
Min track/spacing 6/6 mil (na płytce: ścieżki od 0,2 mm, odstępy 0,2 mm), min hole 0,3 mm,
Solder mask zielona, Silkscreen biały, Quantity 5 (PCB) / 2 (Assembly).

## Zanim zamówisz (gniazda są pionowe jak w oryginale, układ pól i pinów potwierdzony ze zdjęć)
- **Sprawdź miernikiem tor enkoderów na oryginalnej płytce** (bez zasilania, złącza odpięte). Połączenia odczytałem
  ze zdjęć, a kilka odcinków jest schowanych pod układami. Każda para ma mieć przejście: U5.23–U8.8, U5.24–U8.10,
  U5.25–U8.2, U5.26–U8.12, MOTOR-IR 3–U7.5, MOTOR-IR 4–U7.3, AXIS-IR 3–U7.12, AXIS-IR 4–U7.10,
  U7.1–U8.11, U7.7–U8.1, U7.8–U8.13, U7.14–U8.9. Jeśli któraś nie ma, nie zamawiaj.
- Wydrukuj `kicad/mc004r/smd_4layer/render/mc004r_smd4_wydruk_1do1.pdf` w skali 100 % i przyłóż do oryginalnej
  płytki: otwory montażowe, środki gniazd, złącza JST.
- Gniazda montuje PCBWay (J2: Same Sky/CUI **PJ-006A** 5,5/2,0 mm pod standardowy wtyk 5,5/2,1 mm, pionowe, wys. 13,2 mm;
  J4: On-Shore **PJ012-6P6CX** RJ12 pionowe; J5: On-Shore **PJ012-8P8CX** RJ45 pionowe, oba wys. 16,4 mm; w oryginale
  zmierzono 17,0 mm). **Zmierz suwmiarką na oryginalnej płytce wysokość gniazda DC nad laminatem** (w projekcie 13,2 mm)
  i średnicę bolca (2,0 czy 2,1 mm) oraz rozstaw otworów montażowych (w projekcie 55,9 x 45,6 mm).

## Potem
- Pola C18, C28, C31, R5, R6, R7, R11 mają zostać **puste** (jak na oryginalnych płytkach). Nie ma ich w BOM ani CPL, a na rysunku
  montażowym są przekreślone; jeśli PCBWay o nie zapyta, potwierdź „DNP”.
- PCBWay sprawdzi pliki i BOM (1-2 dni) i może zaproponować zamienniki. Rezystory, kondensatory, LED, ferryty:
  akceptuj. Układy scalone, U1, diody, bezpieczniki, złącza: podeślij mi propozycję przed akceptacją.
- Jeśli zapytają o obrót/biegunowość elementu: obowiązuje rysunek montażowy (PDF), nie nadruk.
- Gniazda J2, J4, J5 i listwa J7 nie mają numerów LCSC (PCBWay kupi je np. w Digi-Key / Mouser); zamienników gniazd
  nie akceptuj bez sprawdzenia rysunku (wysokość, rozstaw nóżek). Dostępności tych części nie sprawdzałem.
- Przed pierwszym włączeniem sprawdź miernikiem na gotowej płytce: środkowy pin gniazda DC = plus, brak zwarcia
  12 V–GND, oraz które styki RJ12/RJ45 to 12 V i GND (porównaj z oryginalną płytką), zanim wepniesz pilota.
- Zworka J9 (ALT/AZ, wyjmowana, listwa 3-pin od spodu płytki): na pinach 1-2 = oś ALT; na pinach 2-3 (pin 3 jest
  wolny, to tylko miejsce do przechowania) albo zdjęta = oś AZ. PCBWay ma ją założyć; sprawdź po odbiorze miernikiem:
  na płytce ALT pin 1 listwy J9 ma przejście do masy. JP1-JP3 zostają rozwarte (jak na oryginalnych płytkach; wybierają model montażu).

## Po otrzymaniu
1. Zasil płytkę z 12 V (PICkit sam jej nie uciągnie: J6 pin 2 to główne 5 V płytki, nie używaj `-w`) i zaprogramuj
   PIC przez J6: `pkcmd -p16F886 -f"MC004d.hex" -mpec`, potem odczyt i porównanie.
2. Test na stole: diody IN / 5V / PIC, adapter USB-UART na J7 (`:e1` / `:e2`, 9600 8N1).
