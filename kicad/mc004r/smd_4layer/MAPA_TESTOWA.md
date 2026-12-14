# MC004-R SMD: mapa uruchomieniowa

Plik generowany (`python3 mapa.py`). Współrzędne X, Y w mm od lewego dolnego rogu, patrząc na wierzch
(strona układów scalonych, krawędź z gniazdami na dole). Rysunki: `../orders/pcbway/smd_4layer/*_assembly_*.pdf`.

## Punkty testowe

| Punkt | Strona | X | Y | Sygnał: czego się spodziewać |
|---|---|---|---|---|
| TP1 | wierzch | 11.6 | 24.4 | **12V** (sieć `D12V`): 12 V za wyłącznikiem i L1 (D12V) |
| TP2 | wierzch | 2.1 | 11.3 | **5V** (sieć `VCC`): 4,9-5,1 V |
| TP3 | wierzch | 14.1 | 24.4 | **GND** (sieć `GND`): masa |
| TP4 | wierzch | 40.1 | 45.9 | **GND** (sieć `GND`): masa |
| TP5 | wierzch | 57.1 | 26.4 | **TxRxD** (sieć `TXRX_BUS`): linia danych: spoczynek ok. 5 V |
| TP6 | wierzch | 40.1 | 48.4 | **RX** (sieć `RX_PIC`): nóżka 18 PIC: jak TxRxD (przez 100 kΩ) |
| TP7 | wierzch | 40.1 | 50.9 | **TX** (sieć `TX_PIC`): nóżka 17 PIC: spoczynek 5 V, przy odpowiedzi impulsy |
| TP8 | wierzch | 21.1 | 40.9 | **MCLR** (sieć `MCLR`): ok. 4,7 V (0 V = PIC w resecie) |
| TP9 | wierzch | 26.1 | 28.4 | **EN** (sieć `MOT_EN`): RC0: 5 V gdy silnik włączony |
| TP10 | wierzch | 26.1 | 25.9 | **PWM-A** (sieć `PWM_A`): RC2: PWM 19,5 kHz (kierunek A) |
| TP11 | wierzch | 23.6 | 28.4 | **PWM-B** (sieć `PWM_B`): RC1: PWM 19,5 kHz (kierunek B) |
| TP12 | wierzch | 57.1 | 28.9 | **ENC-RB2** (sieć `ENC_RB2`): enkoder osi A (AXIS-IR 3): prostokąt 0/5 V przy obrocie |
| TP13 | wierzch | 57.1 | 31.4 | **ENC-RB3** (sieć `ENC_RB3`): enkoder silnika B (MOTOR-IR 4): prostokąt 0/5 V przy obrocie |
| TP14 | wierzch | 53.1 | 36.4 | **ENC-RB4** (sieć `ENC_RB4`): enkoder silnika A (MOTOR-IR 3): prostokąt 0/5 V przy obrocie |
| TP15 | wierzch | 57.1 | 33.9 | **ENC-RB5** (sieć `ENC_RB5`): enkoder osi B (AXIS-IR 4): prostokąt 0/5 V przy obrocie |
| TP16 | wierzch | 16.6 | 24.9 | **VMOT** (sieć `VMOT`): 12 V na L293 (za J14, F8, L2) |

## Diody LED

| Element | Strona | X | Y | Opis |
|---|---|---|---|---|
| D10 | wierzch | 19.6 | 27.9 | 5V: wyjście stabilizatora |
| D11 | wierzch | 56.0 | 22.9 | COM: miga, gdy linia danych jest ściągana (rozmowa z pilotem) |
| D12 | wierzch | 44.0 | 49.9 | RC4: sygnał z PIC-a (firmware go przełącza) |
| D18 | wierzch | 20.6 | 13.3 | IN: 12 V z gniazda DC tej płytki (przed wyłącznikiem); na płytce zasilanej przez RJ45 nie świeci |
| D21 | wierzch | 17.1 | 43.9 | MOT: 12 V silnika (za J14, F8) |
| D22 | spód | 22.1 | 5.8 | OUT: 12 V do pilota i drugiej płytki (za J15) |
| D23 | wierzch | 14.6 | 46.4 | PIC: 5 V PIC-a (za J17, F4) |
| D24 | wierzch | 12.1 | 48.9 | ENC: 5 V enkoderów i LM2902 (za J16) |
| D25 | wierzch | 9.6 | 47.9 | M>: silnik w jedną stronę |
| D26 | wierzch | 22.1 | 6.8 | M<: silnik w drugą stronę |
| D27 | wierzch | 56.5 | 12.3 | E1: RB2, enkoder osi A (AXIS-IR 3) |
| D28 | spód | 61.0 | 12.3 | E2: RB3, enkoder silnika B (MOTOR-IR 4) |
| D29 | spód | 31.6 | 24.4 | E3: RB4, enkoder silnika A (MOTOR-IR 3) |
| D30 | spód | 56.5 | 12.3 | E4: RB5, enkoder osi B (AXIS-IR 4) |

## Zworki (J9 wyjmowana; pozostałe lutowane: zwarte fabrycznie oprócz JP1-JP3, przeciąć = rozłączyć)

| Element | Strona | X | Y | Opis |
|---|---|---|---|---|
| J9 | spód | 24.6 | 42.4 | ALT/AZ, listwa 3-pin z wyjmowaną zworką: piny 1-2 = oś 2 (ALT); piny 2-3 lub brak = oś 1 (AZ) |
| J13 | wierzch | 2.5 | 28.9 | 5 V z U1 do reszty płytki |
| J14 | spód | 4.0 | 32.4 | 12 V do silnika |
| J15 | spód | 2.5 | 24.9 | 12 V do pilota i drugiej płytki |
| J16 | spód | 58.0 | 23.4 | 5 V enkoderów i LM2902 (74HC14 zostaje zasilony) |
| J17 | spód | 33.5 | 51.4 | 5 V PIC-a (po przecięciu PIC nie obciąża linii danych) |
| JP1 | spód | 18.6 | 45.4 | P4 JP1 (RA0): rozwarta |
| JP2 | spód | 27.6 | 23.9 | P4 JP2 (RA1): rozwarta |
| JP3 | spód | 24.1 | 23.4 | P4 JP3 (RA2): rozwarta |

## Złącza

| Element | Strona | X | Y | Opis |
|---|---|---|---|---|
| J2 | spód | 13.5 | 7.0 | DC 12 V (środek +) |
| J3 | spód | 2.0 | 15.8 | wyłącznik ON/OFF |
| J4 | spód | 47.2 | 12.3 | RJ12 pilot (HC) |
| J5 | spód | 32.0 | 12.7 | RJ45 druga płytka |
| J6 | wierzch | 30.1 | 48.9 | ICSP PICkit: 1 MCLR, 2 VDD (5 V płytki), 3 GND, 4 PGD, 5 PGC, 6 wolny |
| J7 | spód | 43.5 | 26.9 | UART 5 V: 1 GND, 2 TxRxD (do RX adaptera), 3 TX adaptera (przez D9), 4 DROP |
| J10 | spód | 17.2 | 51.4 | MOTOR: 1 L13/OUT2 (czarny), 3 L12/OUT1 (czerwony) |
| J11 | spód | 61.9 | 40.0 | MOTOR-IR: 1 +5 V, 2 GND, 3 A, 4 B |
| J12 | spód | 61.9 | 24.9 | AXIS-IR: 1 +5 V, 2 GND, 3 A, 4 B |

## Kolejność uruchamiania nowej płytki

1. Bez kabli: omomierz 12 V–GND i 5 V–GND (brak zwarcia).
2. Zasilacz 12 V z ograniczeniem ok. 0,3 A do gniazda DC, zwarty J3 (wyłącznik): LED IN, 5V, PIC, ENC, MOT, OUT świecą;
   TP 5V = 4,9-5,1 V; pobór bez silnika i pilota ok. 20-50 mA.
3. Programowanie PIC przez J6 przy zasilaniu 12 V (bez `-w`): `pkcmd -p16F886 -f"MC004d.hex" -mpec`.
4. Adapter USB-UART 5 V na J7 (9600 8N1): `:e1` + Enter (płytka AZ, zworka J9 zdjęta) albo `:e2` (ALT) -> odpowiedź `=...`;
   LED COM miga przy nadawaniu w obie strony.
5. Enkodery: obrót osi ręką -> migają E1 i E4 (oś); obrót silnika -> migają E2 i E3. Silnik: po komendzie ruchu świeci M> albo M<.
6. Gdy coś nie działa: przetnij zworkę sekcji (J14 silnik, J15 wyjście 12 V, J16 enkodery, J17 PIC) i sprawdź resztę;
   zworkę odtwarza kropla cyny.
