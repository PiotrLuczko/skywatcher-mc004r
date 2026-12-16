# MC004: firmware `MC004d.hex` porównany ze schematem

English version: [FIRMWARE_VS_SCHEMATIC.md](FIRMWARE_VS_SCHEMATIC.md)

Data analizy: 2026-11-18, poprawka 2026-12-13 (enkodery)
Firmware: `forum-stargazerslounge-351363/attachments/MC004d.hex` (identyczny z `MC004d_7fb602.hex`, md5 `0f655be7…`)
Schemat: `forum-stargazerslounge-351363/attachments/Schematic_MC004V1_2025-09-29.pdf` (ozarchie / jmarchbold, rev 1.2)

Pliki w tym katalogu:
- `pic14dasm.py`: własny deasembler PIC16 (14-bit) ze śledzeniem banków RP0/RP1
- `MC004d.asm`: pełna deasemblacja (3723 instrukcje, 0 nierozpoznanych słów)

## Podsumowanie

**Schemat z forum zgadza się z firmware na wszystkich używanych nóżkach oprócz enkoderów (RB3, RB4, RB5).**
Pierwsza wersja raportu (2026-11-18) błędnie podawała pełną zgodność: firmware dekoduje pary RB3+RB4 i RB2+RB5,
a schemat prowadzi enkoder silnika na RB3+RB5 i enkoder osi na RB2+RB4. Oryginalna płytka jest zgodna z firmware,
błąd jest w schemacie (sekcja „Enkodery”).

## Konfiguracja startowa odczytana z kodu (procedura od 0x1112)

| Rejestr | Wartość | Znaczenie |
|---|---|---|
| CONFIG1 | 0x2FE2 | oscylator HS (kwarc), WDT wyłączony, LVP wyłączone, MCLR włączony, bez CP |
| ANSEL / ANSELH | 0x00 / 0x00 | wszystkie piny cyfrowe |
| TRISA | 0xDF | RA5 = wyjście, reszta wejścia |
| TRISB | (nie zapisywany → 0xFF po resecie) | wszystkie wejścia |
| TRISC | 0x80 | RC7 (RX) wejście, RC0–RC6 wyjścia |
| IOCB | 0x3C | przerwanie przy zmianie na RB2, RB3, RB4, RB5 (enkodery) |
| SPBRG / TXSTA | 0x81 / 0x04 (BRGH=1) | 20 MHz / (16 × 130) = **9615 b/s ≈ 9600** → potwierdza kwarc 20 MHz |
| PR2 / T2CON | 0xFF / 0x04 | Timer2 bez preskalera → PWM 20 MHz / (4 × 256) ≈ **19,5 kHz** |
| CCP1CON / CCP2CON | 0x0C / 0x0C | oba moduły w trybie PWM (RC2/CCP1, RC1/CCP2) |
| INTCON / PIE1 | GIE, PEIE, RBIE / RCIE, TMR2IE | przerwania: odbiór UART, Timer2, zmiana PORTB |

Bootloader (0x000–0x0FA) czyta EEPROM[0xFF]. Jeśli bajt jest różny od 0, skacze do aplikacji (0x7FF).
W `MC004d.hex` EEPROM jest cały 0xFF, więc aplikacja startuje. W trybie bootloadera numer osi
to '1' albo '2', zależnie od RA3.

## Nóżka po nóżce: firmware ↔ schemat

| Nóżka | Pin | Co robi firmware | Co jest na schemacie | Zgodność |
|---|---|---|---|---|
| 1 | RE3/MCLR | (sprzętowy reset) | R20 10k do VCC, ICD2 pin 1 | ✅ |
| 2–4 | RA0–RA2 | `MOVF PORTA; ANDLW 0x07` (0x1185): odczyt 3 bitów konfiguracji | zworki P4 (JP1–JP3), podciągnięcia R8–R10 47k | ✅ |
| 5 | RA3 | wybór osi: numer osi '1'/'2' w bootloaderze (0x22), inne stałe przekładni (0x1194–0x11C0) | ALT/AZ: R3 10k do VCC, R4 0 Ω do GND | ✅ |
| 6 | RA4 | **nieużywany** (brak odwołań; T0CS=0, więc nie jest licznikiem) | linia DROP (J1 pin 7 / HC pin 6 przez L7/L11) | ✅ (wejście, firmware ignoruje DROP) |
| 7 | RA5 | wyjście, ustawiane komendą (0xCA4–0xCA6, bit 0 zmiennej 0x75) | **niepodłączony** (krótki odcinek) | ⚠️ do sprawdzenia |
| 9, 10 | OSC1/OSC2 | tryb HS | kwarc 20 MHz + C7/C8 22 pF | ✅ |
| 11 | RC0 | włącznik silnika: BSF przy starcie (0x9A2), BCF przy stopie (0xE43) | L293DD ENABLE1 (pin 1) | ✅ |
| 12 | RC1/CCP2 | PWM kierunek B (CCP2CON przełączany 0xE5C–0xE8A) | przez R45 0 Ω do L293DD INPUT | ✅ |
| 13 | RC2/CCP1 | PWM kierunek A | przez R44 0 Ω do L293DD INPUT | ✅ |
| 14, 16 | RC3, RC5 | nieużywane (wyjścia w stanie 0) | niepodłączone | ✅ |
| 15 | RC4 | przełączany (0x1056–0x105A), prawdopodobnie sygnał testowy | niepodłączony | ✅ (bez wpływu) |
| 17 | RC6/TX | nadawanie UART (TXEN), półdupleks | przez **D3** (katoda do PIC) do TxRxD | ✅ |
| 18 | RC7/RX | odbiór UART | bezpośrednio do TxRxD | ✅ |
| 21, 22 | RB0, RB1 | nieużywane | niepodłączone | ✅ |
| 23–26 | RB2–RB5 | enkodery: `PORTB & 0x3C`, przerwanie IOC; para RB3/RB4 (`ANDLW 0x18`) i para RB2/RB5 | wyjścia 74HC14 (U8), ale w innych parach | ❌ błąd schematu, patrz „Enkodery” |
| 27, 28 | RB6/RB7 | (programowanie ICSP) | ICD2 piny 5/4 | ✅ |
| 20 / 8, 19 | VDD / VSS | | 5 V z 7805 / GND | ✅ |

Wniosek o sterowaniu silnikiem: jeden mostek L293DD jest sterowany przez ENABLE (RC0) i dwa wejścia PWM
(RC1, RC2). Kierunek wybiera to, który z dwóch modułów CCP jest w trybie PWM. Drugi kanał jest wtedy
wyłączony (CCPxCON = 0, pin w stanie 0).

## Enkodery: schemat z forum ma błąd

Procedura przerwania (0x0161–0x01BE) liczy dwie niezależne kwadratury: `ANDLW 0x18` (RB3+RB4) → licznik 0x51–0x53
i `ANDLW 0x24` (RB2+RB5) → licznik 0x54–0x56. Oba kanały jednego enkodera muszą więc trafić do jednej pary, a ich
kolejność decyduje o kierunku liczenia. Przy połączeniach ze schematu każda para dostaje po jednym kanale z dwóch
różnych enkoderów i liczniki nie działają.

Ścieżki oryginału (MC004 Rev F, zdjęcia `forum-stargazerslounge-351363/images/1835532080_mc004front.jpg`
i `1406116967_mc004back.jpg`, porównane z własnymi IMG_1088 i IMG_1094 (spoza repozytorium) oraz
`photos/Photos-1-001/IMG_9617.JPG`):

| Czujnik | LM324 (U7) | 74HC14 (U8) | PIC na oryginale | PIC na schemacie z forum |
|---|---|---|---|---|
| MOTOR-IR 3 (L20, R7) | B: 5 → 7 | 1 → 2 | **RB4** (25) | RB3 |
| MOTOR-IR 4 (L21, R5) | A: 3 → 1 | 11 → 10 | **RB3** (24) | RB5 |
| AXIS-IR 3 (L16, R11) | D: 12 → 14 | 9 → 8 | **RB2** (23) | RB2 |
| AXIS-IR 4 (L17, R6) | C: 10 → 8 | 13 → 12 | **RB5** (26) | RB4 |

Widoczne wprost: U5.25–U8.2, U8.1–R7, L20–R7, L21–R5, L17–U7.10 oraz ścieżki od U7.1, U7.8 i U7.14 do przelotek
pod U8. Wywnioskowane, bo miedź jest schowana pod układami: U5.23–U8.8, U5.24–U8.10, U5.26–U8.12, R5–U7.1,
L16–U7.12. Do potwierdzenia miernikiem (punkt 4 niżej).

R5, R6, R7, R11 oraz C18 są na oryginalnych płytkach nieobsadzone.

**Wzmocnienie (drugi błąd schematu w tej sekcji, poprawiony w projekcie 2026-12-13).** Każdy kanał LM324 jest na
oryginale wzmacniaczem nieodwracającym ×11: 10k z wyjścia na wejście (−) (R32, R38, R35, R41) i 1k z wejścia (−) do
masy (R31, R37, R34, R40). Schemat z forum ma ten 1k z wyjścia do masy, co daje wzmocnienie 1. Widać to na zdjęciach
trzech płytek z forum i obu płytek tego teleskopu (`photos/IMG_9220.JPG`, `photos/IMG_20220823_115008.jpg` oraz
IMG_2355, IMG_1088, IMG_1094 spoza repozytorium). Czujnik enkodera nie ma
własnego wzmacniacza (tylko LED, rezystor i podwójny fototranzystor). W emulatorze (`../simulation/`) 74HC14 przełącza
się przy ok. 0,25 mA prądu czujnika z wzmocnieniem 11, a przy wzmocnieniu 1 dopiero przy ok. 2,8 mA. Prąd
prawdziwego czujnika nie jest zmierzony.

## Do weryfikacji na fizycznej płytce (multimetrem)

1. **RA5 (nóżka 7):** schemat pokazuje ją jako niepodłączoną, a firmware nią steruje. Sprawdzić, czy
   na płytce jest od niej ścieżka (np. do zasilania diod IR enkoderów).
2. **R4 na każdej z dwóch płytek:** obsadzony (0 Ω) daje RA3 = 0, czyli jedną oś. Nieobsadzony daje
   RA3 = 1, czyli drugą oś. Na płytce ze zdjęć R4 jest obsadzony ("0").
3. **Zworki P4:** firmware (0x1185) odczytuje RA2..RA0 i wybiera jeden z czterech zestawów parametrów: wszystkie
   rozwarte 0x98, JP1 (RA0) 0x99, JP2 (RA1) 0x9A, JP3 (RA2) 0x9B (odczytane z działającego firmware w emulatorze).
   Opisy JP2/JP3 na schemacie to „??”; na płytce oryginalnej JP1 = RA0, JP2 = RA1, JP3 = RA2.
4. **Tor enkoderów** (bez zasilania, złącza odpięte), ma być przejście: U5.23–U8.8, U5.24–U8.10, U5.25–U8.2,
   U5.26–U8.12; MOTOR-IR 3–U7.5, MOTOR-IR 4–U7.3, AXIS-IR 3–U7.12, AXIS-IR 4–U7.10; U7.1–U8.11, U7.7–U8.1,
   U7.8–U8.13, U7.14–U8.9.
5. **Wzmocnienie** (bez zasilania): nóżki 2, 6, 9, 13 układu U7 mają do masy ok. 1 kΩ, a nóżki 1, 7, 8, 14 ok. 11 kΩ.
   Przy wzmocnieniu 1 byłoby odwrotnie.

## Uwagi do ewentualnego nowego projektu płytki

- **Połączenia PIC-a zostawić 1:1** z tabelą powyżej, a enkodery według sekcji „Enkodery”. Firmware jest niezmienny.
- **LVP musi zostać wyłączone** (RB3 jest wejściem enkodera). Programować tylko `MC004d.hex` (CONFIG1 0x2FE2).
- **Proponowane ulepszenia:**
  - na linii TxRxD dioda TVS 5 V i rezystor szeregowy ~100 Ω przy RX;
  - bezpiecznik polimerowy na wejściu 12 V;
  - rezystory podciągające na nieużywanych wejściach RB0/RB1.
- **Mechanika** (obrys, otwory, położenie gniazd RJ i JST) wymaga pomiaru oryginału.
