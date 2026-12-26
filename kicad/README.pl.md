# MC004-R: projekt KiCad 9 (dwie płytki: SMD 4 warstwy, THT 2 warstwy)

English version: [README.md](README.md)

Płytka osi do Sky-Watcher Flextube 300P SynScan, zamiennik MC004 Rev F z zabezpieczeniami i ułatwieniami
do uruchamiania. Ten sam układ logiczny i firmware (`MC004d.hex`) co oryginał. Z jednej definicji (`netlist.py`)
powstają dwie płytki; można zbudować jedną albo obie:

- **SMD, 4 warstwy** (`mc004r/smd_4layer/`): rozmiar oryginału 63,8 × 53,3 mm, wprost na jego miejsce.
- **THT, 2 warstwy** (`mc004r/tht_2layer/`): elementy przewlekane, 150 × 166 mm, układy
  w podstawkach: łatwa do naprawy lutownicą, ale potrzebuje własnej obudowy.

Dwie identyczne płytki teleskopu (oś ALT i AZ) różnią się tylko położeniem zworki J9.

Stan (2026-12-16, rewizja D: zworki awaryjne na obu płytkach):

| Płytka | Elementy | ERC | Netlista | DRC |
|---|---|---|---|---|
| SMD | 194 | 0 | 455/455 | 0 naruszeń, 0 niepołączonych |
| THT | 196 | 0 | 451/451 | 0 naruszeń, 0 niepołączonych |

Na obu tor enkoderów i jego wzmocnienie zgadzają się z oryginałem, zabezpieczenia awaryjne są w stanie fabrycznym,
a oryginalny firmware działa na emulowanych płytkach (`../simulation`). DRC zgłasza na każdej 9 „net_conflict”:
nóżki celowo niepodłączone. Gniazda RJ12/RJ45/DC są **pionowe** jak w oryginale (dobrane ze zdjęć, nie z pomiaru:
przed zamówieniem przymiarka, patrz „Otwarte sprawy”).

## Wymagania

- KiCad **9.0** z `kicad-cli` w PATH i modułem Python `pcbnew` (Mint/Ubuntu: `ppa:kicad/kicad-9.0-releases`;
  wersja 7 z repozytorium i flatpak 10 się nie nadają; KiCad 10 podniósłby format plików).
- Biblioteki footprintów i symboli **w wersji 9** (`sudo apt install kicad-footprints kicad-symbols`; na tym
  komputerze systemowe zostały w wersji 7, więc skrypty biorą je z `~/opt/kicad9-libs`, patrz `kicadlibs.py`).
- Freerouting 2.5.0 w `~/opt/freerouting-app/freerouting-2.5.0-linux-x64/bin/freerouting` (ścieżka w `route.py`), Java.

## Budowanie

Projekt jest generowany z Pythona: `netlist.py` zawiera elementy i połączenia, `netlist_smd.py` robi z nich płytkę SMD,
a `netlist_tht.py` płytkę THT, `variants.py` mówi, gdzie idą pliki każdej płytki, `part_numbers.py` przypisuje
wartościom numery do zamówienia (`LCSC` dla SMD, `LCSC_THT` dla THT), a `orig.py` trzyma zmierzone wymiary oryginału.
Rozmieszczenie jest w `board_smd.py` i `board_tht.py`. **Nie edytuj ręcznie** `.kicad_sch` / `.kicad_pcb`: kolejne
budowanie nadpisze zmiany.

```
python3 build.py [smd4|tht|all]          # schemat, rozmieszczenie, import istniejących ścieżek (.ses), wykończenie, kontrole, zamówienie
python3 build.py [smd4|tht|all] route    # to samo ze świeżym trasowaniem (po każdej zmianie połączeń/obudów/rozmieszczenia; 5-10 min na płytkę)
python3 build.py [smd4|tht|all] check    # tylko kontrole
python3 -B -m unittest discover -s tests # definicja obu płytek
```

Bez nazwy płytki budowana jest płytka SMD.

Trasowanie nie jest powtarzalne co do ścieżki (Freerouting); czasem kończy z 1-2 niepołączonymi, wtedy uruchomić
ponownie (`route.py auto` robi to sam, do 4 prób). Przy ścieżkach 12 V szerszych niż 0,8 mm autorouter zwykle nie kończy
pracy (zmienne `PWRW` i `REACH` w `board_smd.py`).

## Płytka SMD

- 4 warstwy, wylewka GND na wszystkich, elementy po obu stronach; **bez podziału na sekcje**: element leży jak
  najbliżej pinów, z którymi się łączy, najpierw na wierzchu. Układy scalone, LED, punkty testowe, zworki i ICSP
  w miarę możliwości na wierzchu; gniazda RJ/DC (pionowe) i złącza JST-PH (kątowe) od spodu jak w oryginale.
- Gniazda: J5 RJ45 On-Shore **PJ012-8P8CX**, J4 RJ12 On-Shore **PJ012-6P6CX** (oba 16,4 mm wysokości, pola takie same
  jak w gniazdach poziomych), J2 DC 5,5/2,0 Same Sky (CUI) **PJ-006A** (13,2 mm). Układ pól gniazda DC zgadza się
  z nieobsadzonym footprintem „PWR” na oryginalnej płytce AZ (zdjęcie IMG_9618, dokładność ok. 0,5 mm); gniazda RJ
  wyglądają na zdjęciach jak ten typ (wejście od góry, nóżki po stronie wnętrza płytki, zatrzask przy krawędzi).
- Ścieżki: sygnały 0,25 mm (zwężenia przy polach min. 0,2), 5 V 0,4, masa 0,6, **12 V / silnik 0,8 mm**;
  przelotki 0,6/0,3, 5 V i masa 0,8/0,4, 12 V 1,0/0,5 (kilka przelotek toru 12 V/silnika zostaje 0,6/0,3 lub 0,8/0,4
  z braku miejsca; obciążalność przelotki 0,6/0,3 to ok. 1,8 A przy +10 °C, więc wystarcza).
  Odstępy 0,2 mm (kontrola DRC z marginesem 0,17). **Zamawiać z miedzią 1 oz także na warstwach wewnętrznych.**
- Chłodzenie: pole radiatora U1 i nóżki GND U6 połączone z wylewką bez mostków termicznych; pod radiatorem U1
  na pozostałych warstwach tylko wylewka GND i ok. 15 przelotek; przy U6 ok. 15 przelotek GND; PTC F1/F3 min. 6 mm
  od U1. Razem ok. 70 przelotek GND łączących wylewki (liczby zmieniają się nieco przy każdym trasowaniu).
- Wokół otworów montażowych (promień 3,8 mm) nie ma miedzi; elementy min. 3,6 mm od środka otworu.
- Wymiary jak oryginał (`orig.py`): otwory 55,9 × 45,6 mm, środki gniazd DC 15,0 / RJ45 31,95 / RJ12 47,15 mm od lewej
  krawędzi, MOTOR na górnej krawędzi, PWR_SW po lewej, MOTOR-IR i AXIS-IR po prawej (widok od strony układów).
- Opisy: na nadruku mieści się tylko część oznaczeń (ok. 90 ukrytych: napis nie może leżeć pod korpusem innej
  części, bo po montażu nie dałoby się go przeczytać). Komplet jest na rysunkach montażowych
  (`*_assembly_top/bottom.pdf`) i w `BRINGUP_MAP.md`.

## Płytka THT

- 2 warstwy, wylewka GND na obu, 150 × 166 mm. Cztery otwory oryginału H1–H4, gniazda i złącza JST-PH zachowują
  wzajemne położenie na środku płytki, więc wystaje ona tak samo daleko poza oryginał z każdej strony (43 mm w lewo
  i w prawo, 56 mm w górę i w dół); cztery kolejne otwory M3 H5–H8 są 5 mm od rogów, do własnej obudowy. Gniazda J2,
  J4, J5 to te same pionowe co na płytce SMD, od spodu (wtyczka wchodzi od dołu, przez pokrywę), z nazwami pod nimi;
  złącza JST-PH stoją na wierzchu.
- **Pasek serwisowy** wzdłuż prawej krawędzi, obok układów enkodera U7 i U8: wszystko, co po pierwszych testach może
  trzeba będzie przeciąć, zmostkować, przelutować albo wymienić, z miejscem dookoła na grot: JP4 (wybór enkoderów),
  JP5 z D3 (wybór nadawania), JP6 z R50 (tor odbioru), R89 z TP17 (RA5), punkty pomiarowe ENC-RB2..RB5
  i kondensatory filtrów enkodera C25, C26, C29, C30 (wartość zakładana, otwarta kwestia 2). Między nimi nie ma
  żadnej innej części.
- Poza paskiem, jak na płytce SMD, element leży jak najbliżej nóżek, z którymi się łączy. Diody diagnostyczne stoją
  w jednym opisanym rzędzie wzdłuż górnej krawędzi.
- Wyłącznie elementy przewlekane: układy DIP w podstawkach (PCBWay je wkłada, PIC czysty), rezystory osiowe, stojące
  ferryty 3 A, bezpieczniki polimerowe Bourns MF-R (footprinty dobrane do korpusów), bezpiecznik samochodowy ATO 5 A
  F10 w gnieździe, L7805 leżący, C1 ceramiczny X7R z wyprowadzeniami.
- Zworki zasilania J13–J17 to pola zwarte miedzią z otworami 2,54 mm: przeciąć mostek = rozłączyć, w otwory wchodzi
  drut albo listwa ze zworką. P4 (na płytce SMD JP1–JP3) to J8, listwa 2×3 bez zworek.
- Ścieżki: sygnały 0,4 mm (0,24–0,3 mm tam, gdzie przechodzą między nóżkami), 5 V 0,6 mm, 12 V / silnik 1,0 mm;
  tam, gdzie ścieżka 12 V przechodzi między nóżkami, zwęża się do 0,75 mm (razem ok. 17 cm). Pola JP5, JP6 i C3 mogą być 0,2 mm od siebie (ich własny rozstaw): osobna reguła DRC
  w `mc004r_tht.kicad_dru`, ograniczona do tych trzech części.
- Na nadruku są wszystkie oznaczenia i opisy; są też na rysunkach montażowych i w `BRINGUP_MAP.md`. Żaden napis
  nie leży pod korpusem innej części. Wydruk 1:1 (`mc004r/tht_2layer/render/mc004r_tht_print_1to1.pdf`) jest na A3.

## Zmiany względem oryginału

- **Nadawanie:** TX PIC-a → Q2 → bramka 74HC14 → Q1 (2N7002) ściąga linię przez R77 100 Ω (zamiast diody D3 wprost
  z nóżki TX). W spoczynku, w resecie, bez PIC-a i bez zasilania PIC-a linia jest wolna.
- **Odbiór:** RX i DROP przez 100 kΩ (zamiast bezpośrednio).
- **Enkodery** jak na oryginalnej płytce, a nie jak na schemacie z forum (ma zamienione linie): MOTOR-IR 3 → RB4,
  MOTOR-IR 4 → RB3, AXIS-IR 3 → RB2, AXIS-IR 4 → RB5. Dowody: `../analysis/FIRMWARE_VS_SCHEMATIC.pl.md`, „Enkodery”.
- **Wzmacniacze enkoderów** ×11 jak na oryginale: 10k z wyjścia na wejście (−), 1k (R31, R34, R37, R40) z wejścia (−)
  do masy. Schemat z forum ma ten 1k z wyjścia do masy, czyli wzmocnienie 1: czujnik musiałby dawać ok. 2,8 mA
  zamiast 0,25 mA. Poprawione 2026-12-13; `verify.py` sprawdza wzmocnienie wszystkich czterech kanałów.
- **Puste pola (DNP)** jak w oryginale: C18 (wyjścia L293), C28 i C31 (linie TxRxD i DROP) oraz R5, R6, R7, R11
  (obejścia wzmacniaczy, potrzebne tylko bez U7); lista w `part_numbers.py`.
- **LM324 → LM2902** (−40…125 °C), stabilizator L78M05ABDT na SMD i L7805ABV na THT (oba −40 °C), C1 ceramiczny
  10 µF/50 V X7R.
- **ALT/AZ:** J9 zamiast R4: listwa 3-pin (na płytce SMD od spodu) z wyjmowaną zworką; piny 1-2 = RA3 niski = oś 2 = ALT,
  piny 2-3 (pin 3 wolny, parking) albo brak zworki = oś 1 = AZ
  (firmware 0x022 i 0x082F).
- **P4 (JP1–JP3):** zworki lutowane na SMD, listwa 2×3 J8 na THT; fabrycznie rozwarte, opisane jak na oryginale: JP1 = RA0, JP2 = RA1, JP3 = RA2.
  Firmware (0x1185) wybiera nimi model montażu: przełożenia, impulsy na obrót i kierunek silnika (rozwarte 0x98,
  JP1 0x99, JP2 0x9A, JP3 0x9B). Na obu oryginalnych płytkach tego teleskopu zworki są rozwarte. Jeśli oś kręci się
  w złą stronę albo goto chybia, warto spróbować JP2 na obu płytkach (tak było w innym Flextube 300P z forum).
- **ICSP J6** w kolejności PICkit (1 MCLR … 6 wolny); oryginalne ICD2 ma numerację odwrotną. **UART J7**, 17 punktów
  testowych, 14 diod LED, zworki zasilania.
- Nieużywane wejścia RB0, RB1 i linie PGC/PGD ściągnięte do masy przez 100 kΩ (w oryginale „wiszą”).
- **Zabezpieczenia awaryjne** JP4, JP5 + D3, JP6, R89 + TP17: patrz „Zabezpieczenia awaryjne” niżej.

### Zabezpieczenia

Wartości płytki SMD; tam, gdzie płytka THT się różni, jej wartość jest w nawiasie.

| Zagrożenie | Zabezpieczenie |
|---|---|
| Zwarcie, zasilanie z gniazda samochodowego | F10 bezpiecznik 5 A (THT: samochodowy ATO) + F1 PTC 2 A (THT: 1,85 A) (PTC działa pierwszy; płynie przez niego prąd całego teleskopu) |
| Odwrotna polaryzacja zasilania | D1 SS34 (THT: 1N5822) na wejściu; LED „IN” nie świeci |
| Przepięcia na 12 V | D4 TVS o napięciu pracy 18 V (SMBJ18A; THT: P6KE22A) na szynie D12V (za wyłącznikiem J3 — chroni także płytkę AZ zasilaną przez RJ45 i wyzwala F3 przy odwrotnej polaryzacji na RJ45). Zasilacz 19 V **nie** wyzwala ochrony; przy 24 V dioda się poświęca (zwarcie) i wyzwala F1/F10 lub F3 |
| Zwarcie w stabilizatorze (12 V na 5 V) | D16 TVS 6 V (THT: 6,8 V): ochrona częściowa (do zadziałania F1 napięcie może dojść do 8–10 V), dioda do wymiany |
| 5 V wyżej niż wejście stabilizatora | D17 |
| 12–15 V na linii danych lub DROP (źle wpięty kabel) | D5/D6 TVS 18 V (THT: 22 V) (nie przewodzą przy napięciu akumulatora), R50/R51 100 kΩ do PIC-a, Q1 60 V + R77, F2/F3 na wyjściach 12 V |
| Zły / niewgrany firmware, PIC w resecie | 10 kΩ ściągające EN, IN1, IN2 (silnik stoi); R52 trzyma nadawanie w spoczynku |
| Zły firmware ustawia wejścia jako wyjścia | rezystory szeregowe: 1 kΩ RA0–RA3, 47 kΩ RB2–RB5, 100 kΩ RX/RA4, 220 Ω RC0–RC2 i TX |
| Zwarcie przewodów silnika / zablokowany silnik | F8 PTC 0,75 A + zabezpieczenie termiczne L293 |
| Zwarcie w kablu czujnika, wtyk w złym złączu | F9 PTC na zasilaniu czujników |
| Zwarcie / awaria układu scalonego | PTC na zasilaniu każdego układu: F4 PIC, F5 LM2902, F6 74HC14 (0,2 A; THT: 0,1 A), F7 L293 (0,5 A; THT: 0,2 A) |
| Programowanie PICkitem | D15 blokuje powrót 12 V z MCLR; programować tylko przy zasilaniu 12 V (J6 pin 2 = główne 5 V, bez `-w`) |
| Dwie płytki ustawione na tę samą oś | nadawanie typu „otwarty dren”: konflikt nic nie psuje |

### Zworki zasilania (lutowane, zwarte fabrycznie; przeciąć = rozłączyć, kropla cyny = połączyć)

Na płytce THT pola mają otwory 2,54 mm na drut albo listwę ze zworką.

J13 5 V z U1 → reszta; J14 12 V → silnik; J15 12 V → pilot i druga płytka; J16 5 V → czujniki i LM2902
(74HC14 zostaje zasilony, bo idzie przez niego nadawanie); J17 5 V → PIC. Po przecięciu J17 (lub zadziałaniu F4)
PIC jest naprawdę bez zasilania i **nie obciąża linii danych** (przy JP5 w stanie fabrycznym): podciągnięcia PIC-a są
na jego zasilaniu, wejścia mają 47–100 kΩ, R76 rozładowuje zasilanie, Q2 odcina nóżkę TX.

### Zabezpieczenia awaryjne

Miejsca, w których domysł z projektu da się poprawić na płytce, bez zamawiania nowej. Każde jest fabrycznie ustawione
tak, jak projekt uznaje za dobre (`fallbacks.py`; `verify.py` sprawdza stan fabryczny, `fix_silk.py` obecność opisów na
nadruku). Mają je obie płytki; gdzie leżą: `BRINGUP_MAP.md` danej płytki.

| Zabezpieczenie | Wątpliwość | Stan fabryczny | Jeśli okaże się złe |
|---|---|---|---|
| JP4 (ENC SEL), 4 pary | linie enkoderów do RB2–RB5 odczytane ze zdjęć i firmware; kilka odcinków chowa się pod układami | 4 mostki miedziane: każde wyjście 74HC14 (pole opisane czujnikiem: AX = AXIS-IR, MO = MOTOR-IR, A/B = styk 3/4) do nóżki PIC-a opisanej obok (RB2..RB5) | przeciąć mostki danych par i połączyć drutem każde pole 74HC14 z właściwym polem RB. W emulatorze firmware liczy pozycję z enkodera osi (RB2, RB5): zamienione RB2/RB5 liczą wstecz, zamienione RB3/RB4 nic nie zmieniają |
| JP5 (TX SEL) + D3 | nadawanie przez Q1 jest nowe i niesprawdzone na sprzęcie | środkowe pole (linia danych) zwarte ze stroną Q1; D3 zamontowana, ale nieużywana | przeciąć ten mostek i zalutować środkowe pole z drugim skrajnym: nadawanie przez D3 wprost z nóżki TX, jak w oryginale (stan niski ok. 0,7 V). Wtedy, jak w oryginale, niezasilony PIC (przecięta J17, zadziałał F4) obciąża linię danych przez D3, a 12 V na linii dochodzi do nóżki TX |
| JP6 (RX BYP) | odbiór przez R50 100 kΩ jest nowy | rozwarta: RX przez R50 | zalutować: RX wprost z linii, jak w oryginale |
| R89 + TP17 (RA5) | firmware steruje RA5, schemat z forum zostawia ją niepodłączoną | RA5 przez R89 1 kΩ tylko do pola TP17 | jeśli RA5 okaże się podłączona w oryginale, poprowadzić drut z TP17 |

### Diody LED

IN (12 V z gniazda DC tej płytki, przed wyłącznikiem; na płytce zasilanej przez RJ45 nie świeci), 5V, COM, RC4,
MOT i PIC (zgaszona = przecięta zworka albo zadziałał bezpiecznik: J14/F8, J17/F4), OUT i ENC (zgaszona = przecięta
zworka J15 lub J16; siedzą przed dwoma bezpiecznikami swojej sekcji i świecą dalej, gdy jeden zadziała: po F2 gaśnie
pilot, po F3 gaśnie dioda 5V na drugiej płytce, po F5 lub F9 E1–E4 przestają migać), M> / M< (kierunek silnika),
E1–E4 (enkodery). Położenie i opis: `mc004r/<folder płytki>/BRINGUP_MAP.md`.

### Praca na mrozie

Części −40 °C z wyjątkiem: kwarc SMD (−20 °C), złącza JST-PH (−25 °C), gniazdo DC J2 Same Sky PJ-006A
(−25…70 °C), gniazdo RJ12 J4 On-Shore PJ012-6P6CX (−25…90 °C), **U6 HGSEMI L293DDM (−20…85 °C; oryginalny
ST L293DD ma 0…70 °C)**. Na płytce THT: **U6 ST L293D (0…70 °C, w podstawce: łatwo wymienić)** i ferryty
(−25…85 °C). Po montażu warto dać lakier ochronny (rosa i szron).

## Zamówienie (PCBWay, pełny montaż)

`mc004r/orders/pcbway/smd_4layer/` (SMD) i `mc004r/orders/pcbway/tht_2layer/` (THT), w każdym: Gerber, BOM (części producenta + LCSC jako preferowany dostawca), CPL
(przewlekane: środek pól), rysunki montażowe PDF (wierzch i spód, wszystkie oznaczenia i biegunowość),
`ASSEMBLY_NOTES.txt`, `ORDER.md`, `MC004d.hex`, `preview/`. Punkt zerowy: lewy dolny róg płytki.
PCBWay montuje **wszystko**, także gniazda J2, J4, J5 i listwy J7, J9 (na SMD te pięć pozycji bez numeru LCSC, kupowane
wg numeru producenta; zamienników gniazd nie akceptować bez sprawdzenia wysokości i rozstawu nóżek).
To, co PCBWay kupuje do części, ale nie lutuje jako osobnej części, ma własną pozycję w BOM z oznaczeniami części,
które tego potrzebują: zworka J9 na obu płytkach, na THT także podstawki układów i bezpiecznik samochodowy 5 A;
`check_bom.py` sprawdza, czy każda jest. `ASSEMBLY_NOTES.txt` jest celowo krótki (ok. 15 linii), żeby fabryka
przeczytała go do końca. `ORDER.md` ma listę „Before you order” (przed zamówieniem).
J6/J7/J9 na SMD: listwy SMD Amphenol 95293-401A06LF / -401A04LF / -401A03LF (footprint `…SMD_Pin1Right`, zgodny z rysunkiem
producenta). THT: PCBWay lutuje podstawki i wkłada układy; części, których numerów nie udało się potwierdzić
(`NOT_CHECKED_THT` w `part_numbers.py`), wypisuje jej `ORDER.md`. Paczki JLCPCB wycofane 2026-11-26.
Co gdzie wgrać: `mc004r/orders/UPLOAD_GUIDE.md`.

## Otwarte sprawy

1. **Wysokość gniazd pionowych względem pokrywy:** układ pól i numeracja nóżek J2 (DC), J4 (RJ12), J5 (RJ45) oraz
   złączy J10 (MOTOR: pin 1 = L13/OUT2 czarny, pin 3 = L12/OUT1 czerwony), J11 i J12 potwierdzone ze zdjęć obu stron
   oryginalnych płytek (`photos/Photos-1-001/IMG_9612..9618.JPG` oraz IMG_1088..1094 spoza repozytorium). Przed zamówieniem
   przyłożyć wydruk 1:1 do oryginału i zmierzyć suwmiarką wysokość gniazda DC (13,2 mm w PJ-006A, bolec 2,0 mm
   pod wtyk 5,5/2,1 mm) oraz rozstaw otworów montażowych. Gniazda RJ zmierzone: 17,0 mm w oryginale, 16,4 mm w PJ012.
2. Wartości C25, C26, C29, C30 (filtry enkoderów, przyjęto 1 nF), C3, C12 (pola C18, C19, C20 przy złączu MOTOR
   oraz C28 i C31 przy liniach pilota są w oryginale fabrycznie nieobsadzone).
3. Pobór prądu przy ruchu obu osi: od niego zależą F1 (2 A; THT 1,85 A), F3 (1,5 A; THT 1,6 A), F8 (0,75 A);
   przyjęte bez pomiaru.
4. Nowe fragmenty układu (nadawanie Q2 + 74HC14 + Q1, odbiór przez 100 kΩ) nie były jeszcze testowane na fizycznej
   płytce; JP5 i JP6 przełączają je z powrotem na drogi z oryginału.
5. **Tor enkoderów na oryginale potwierdzić miernikiem** (lista par: `ORDER.md`, „Before you order”): odczytany ze
   zdjęć i firmware, ale kilka odcinków jest schowanych pod układami; JP4 pozwala przełączyć linie.
6. Płytka THT: numery z `NOT_CHECKED_THT` (22 pF, MF-R020, MF-R185, bezpiecznik ATO, ferryty, listwy) nie zostały
   potwierdzone w LCSC; sprawdzić je w wycenie PCBWay.

Historia recenzji i poprawek: `../analysis/REVIEW_2026-11-26.pl.md`.
