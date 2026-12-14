"""MC004-R: pełna lista elementów i połączeń (jedno źródło prawdy dla schematu i PCB).

Tu są POŁĄCZENIA i opisy elementów; obudowy w tym pliku są przewlekane (historycznie: wariant „jedna_plytka”,
wycofany 2026-11-26, archiwum mc004r/jedna_plytka_archiwum_2026-11-26.zip). Produkowana płytka SMD powstaje
z tej listy przez netlist_smd.py (zamiana obudów i wartości na SMD -> PARTS4).

Połączenia PIC16F886 odczytane ze schematu ozarchie (Schematic_MC004V1_2025-09-29.pdf) i sprawdzone z
deasemblacją firmware MC004d.hex (../analysis/RAPORT_firmware_vs_schemat.md). Wyjątek: tor enkoderów (U7, U8 ->
RB2-RB5) jest wg ścieżek na zdjęciach oryginału i firmware, bo schemat ma tam błąd. Zmiany względem oryginału są
oznaczone w polu `note` słowem NOWE lub ZMIANA.

Nazwy sieci (zasilanie, w kolejności od gniazda):
  PWR_IN → [F10 bezpiecznik 5 A] → PWR_FUSED → [F1 PTC 2 A] → 12V_F → [D1] → 12V_P (LED „IN”)
  → wyłącznik w pokrywie → 12V_SW → [L1] → D12V (TVS D4) → 7805 → VCC_REG → [J13] → VCC (5 V)
  D12V → [J15] → D12V_OUT → [F2] → pilot;  D12V_OUT → [F3] → druga płytka;  D12V → [J14] → [F8] → [L2] → VMOT (silnik)
  VCC → [J17] → [F4] → VCC_U5 (PIC + jego podciągnięcia);  VCC → [F6] → VCC_U8 (74HC14, także nadawanie)
  VCC → [F7] → VCC_U6 (L293);  VCC → [J16] → VCC_ENCS → [F5] → VCC_U7 (LM2902), → [F9] → VCC_ENC (czujniki)
Komunikacja:
  TXRX_BUS / DROP_BUS: wspólne linie pilota, drugiej płytki i złącza UART (TVS D5/D6, podciągnięcia R2/R1).
  odbiór:   TXRX_BUS → [R50 100k] → RX_PIC;   DROP_BUS → [R51 100k] → DROP_PIC (RA4, firmware ignoruje)
  nadawanie: TX_PIC → [R69] → TX_SRC → [Q2, bramka na VCC_U5] → TX_BUF (R52 do VCC) → 74HC14 → TX_INV → Q1 →
             Q1_D → [R77 100R] → TXRX_BUS.  PIC bez zasilania nie obciąża linii i nie może jej ściągnąć.
"""

FP_R = 'Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal'
FP_C = 'Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm'
FP_L = 'Inductor_THT:L_Axial_L5.3mm_D2.2mm_P10.16mm_Horizontal_Vishay_IM-1'
FP_LED = 'LED_THT:LED_D3.0mm'
FP_DO35 = 'Diode_THT:D_DO-35_SOD27_P7.62mm_Horizontal'
FP_DO41 = 'Diode_THT:D_DO-41_SOD81_P10.16mm_Horizontal'
FP_DO15 = 'Diode_THT:D_DO-15_P12.70mm_Horizontal'
FP_DO201 = 'Diode_THT:D_DO-201AD_P15.24mm_Horizontal'
FP_PTC = 'Fuse:Fuse_Bourns_MF-RHT050'          # radialny PTC, raster 5,1 mm (seria Bourns MF-R)
FP_PTC_BIG = 'Fuse:Fuse_Bourns_MF-RHT200'      # większy korpus (MF-R160 / MF-R200), ten sam raster 5,1 mm
FP_TO92 = 'Package_TO_SOT_THT:TO-92_Inline_Wide'
FP_TP = 'TestPoint:TestPoint_THTPad_D1.5mm_Drill0.7mm'

PARTS = []


def P(ref, lib, value, fp, pins, note='', group='misc'):
    PARTS.append(dict(ref=ref, lib=lib, value=value, fp=fp, pins=pins, note=note, group=group))


def R(ref, value, a, b, note='', group='misc'):
    P(ref, 'Device:R', value, FP_R, {'1': a, '2': b}, note, group)


def C(ref, value, a, b, note='', group='misc'):
    P(ref, 'Device:C', value, FP_C, {'1': a, '2': b}, note, group)


def FB(ref, a, b, note='', group='misc'):
    P(ref, 'Device:FerriteBead', 'ferryt osiowy', FP_L, {'1': a, '2': b}, note, group)


def PTC(ref, value, a, b, note='', group='misc'):
    P(ref, 'Device:Polyfuse', value, FP_PTC, {'1': a, '2': b}, note, group)


def D(ref, value, fp, k, a, note='', group='misc', lib='Device:D'):
    P(ref, lib, value, fp, {'1': k, '2': a}, note, group)


# ---------------------------------------------------------------- zasilanie
g = 'power'
P('J2', 'Connector:Barrel_Jack_Switch', 'DC 12V 5.5/2.1', 'Connector_BarrelJack:BarrelJack_Horizontal',
  {'1': 'PWR_IN', '2': 'PWR_RET2', '3': 'PWR_RET3'}, 'gniazdo „Power DC 12V”, od spodu płytki', g)
FB('L3', 'PWR_RET2', 'GND', group=g)
FB('L22', 'PWR_RET3', 'GND', group=g)
P('F10', 'Device:Fuse', 'ATO 5A', 'Fuse:FuseHolder_Blade_ATO_Littelfuse_FLR_178.6165',
  {'1': 'PWR_IN', '2': 'PWR_FUSED'},
  'NOWE: wymienny bezpiecznik samochodowy (płytkowy ATO 5 A); ostateczne zabezpieczenie przy zasilaniu z auta; '
  '5 A, żeby PTC F1 (wyzwala przy ok. 4 A) zadziałał pierwszy', g)
P('F1', 'Device:Polyfuse', 'MF-R200 (2,0 A)', FP_PTC_BIG, {'1': 'PWR_FUSED', '2': '12V_F'},
  'NOWE: bezpiecznik polimerowy, sam wraca po ostygnięciu. Płynie przez niego prąd CAŁEGO teleskopu (obie płytki, '
  'oba silniki, pilot), dlatego 2 A; wartość potwierdzić pomiarem poboru przy ruchu obu osi', g)
D('D1', '1N5822', FP_DO201, '12V_P', '12V_F',
  'ZMIANA: na wejściu; blokuje odwrotną polaryzację przy każdym prądzie (3 A, 40 V)', g, 'Device:D_Schottky')
D('D4', 'P6KE18A', FP_DO15, 'D12V', 'GND',
  'NOWE: TVS 18 V (przewodzi od ok. 20 V) na głównej szynie D12V (za wyłącznikiem J3), dzięki czemu chroni także '
  'drugą płytkę (AZ) zasilaną wyłącznie przez RJ45 (oraz wyzwala F3 przy odwrotnym podaniu 12 V na RJ45). '
  'Zasilacz 19 V NIE wyzwala ochrony; przy 24 V dioda ulega zwarciu i wyzwala F1/F10 (lub F3)', g,
  'Device:D_TVS')
R('R70', '4k7', '12V_P', 'LED_IN_A', 'NOWE', g)
D('D18', 'zielona 3mm', FP_LED, 'GND', 'LED_IN_A',
  'NOWE: LED „12V IN” (napięcie z gniazda DC tej płytki, przed wyłącznikiem); nie świeci = brak zasilania z gniazda, '
  'odwrotna polaryzacja albo płytka zasilana tylko przez RJ45 (wtedy to normalne)', g, 'Device:LED')
P('J3', 'Connector_Generic:Conn_01x02', 'ON/OFF', 'Connector_JST:JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical',
  {'1': '12V_P', '2': '12V_SW'}, 'wyłącznik ON/OFF w pokrywie; JST-PH 2,0 mm jak w oryginale', g)
C('C12', '100n/50V', '12V_SW', 'GND', group=g)
FB('L1', '12V_SW', 'D12V', group=g)
P('C1', 'Device:C_Polarized', '47u/50V', 'Capacitor_THT:CP_Radial_D6.3mm_P2.50mm', {'1': 'D12V', '2': 'GND'},
  'ZMIANA: 50 V zamiast 25 V', g)
C('C2', '100n/50V', 'D12V', 'GND', group=g)
P('U1', 'Regulator_Linear:L7805', 'L7805', 'Package_TO_SOT_THT:TO-220-3_Horizontal_TabDown',
  {'1': 'D12V', '2': 'GND', '3': 'VCC_REG'}, 'ZMIANA: TO-220 leżący (było DPAK); ma wewnętrzne ograniczenie prądu i temperatury', g)
D('D17', '1N4007', FP_DO41, 'D12V', 'VCC_REG', 'NOWE: chroni 7805 gdy 5 V jest wyżej niż wejście', g)
P('C3', 'Device:C_Polarized', '10u/50V', 'Capacitor_THT:CP_Radial_D6.3mm_P2.50mm', {'1': 'VCC_REG', '2': 'GND'}, group=g)
C('C4', '100n', 'VCC_REG', 'GND', group=g)
P('J13', 'Connector_Generic:Conn_01x02', 'ZW 5V', 'Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical', {'1': 'VCC_REG', '2': 'VCC'},
  'NOWE: zworka sekcji; zdjęta = 5 V z 7805 odłączone od reszty płytki (test stabilizatora)', g)
D('D16', 'P6KE6.8A', FP_DO15, 'VCC', 'GND',
  'NOWE: ogranicza 5 V przy zwarciu 7805 (ochrona częściowa: do zadziałania F1/F10 napięcie może dojść do 8-10 V; '
  'dioda zwykle ulega wtedy zwarciu i trzeba ją wymienić)', g, 'Device:D_TVS')

# ---------------------------------------------------------------- gniazda pilota i drugiej płytki
g = 'bus'
P('J4', 'Connector:RJ12', 'HC', 'Connector_RJ:RJ12_Amphenol_54601-x06_Horizontal',
  {'1': None, '2': 'HC_TXRX', '3': 'HC_12V', '4': 'HC_TXRX', '5': 'HC_GND', '6': 'HC_DROP'},
  'gniazdo pilota „HC”, od spodu płytki', g)
P('J15', 'Connector_Generic:Conn_01x02', 'ZW 12V WYJ', 'Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical', {'1': 'D12V', '2': 'D12V_OUT'},
  'NOWE: zworka sekcji; zdjęta = brak 12 V do pilota i płytki AZ', 'power')
PTC('F2', 'MF-R050 (0,5 A)', 'D12V_OUT', 'D12V_HC', 'NOWE: 12 V do pilota; zwarcie w źle wpiętym kablu nie spali płytki', 'power')
FB('L8', 'D12V_HC', 'HC_12V', group=g)
FB('L9', 'HC_TXRX', 'TXRX_BUS', group=g)
FB('L10', 'HC_GND', 'GND', group=g)
FB('L23', 'HC_GND', 'GND', group=g)
FB('L11', 'HC_DROP', 'DROP_BUS', group=g)
C('C33', '100n/50V', 'D12V', 'GND', group=g)
P('J5', 'Connector:RJ45', 'AZ MOTOR', 'Connector_RJ:RJ45_Amphenol_54602-x08_Horizontal',
  {'1': 'J1_12V', '2': None, '3': 'J1_TXRX', '4': 'J1_12V', '5': 'J1_TXRX', '6': 'J1_GND', '7': 'J1_DROP',
   '8': 'J1_GND'}, 'gniazdo „AZ MOTOR” do płytki osi AZ, od spodu płytki', g)
P('F3', 'Device:Polyfuse', 'MF-R160 (1,6 A)', FP_PTC_BIG, {'1': 'D12V_OUT', '2': 'D12V_J1'},
  'NOWE: 12 V do płytki AZ (zasila też jej silnik); 1,6 A (SMD 1,5 A), poniżej F1', 'power')
FB('L4', 'D12V_J1', 'J1_12V', group=g)
FB('L5', 'J1_TXRX', 'TXRX_BUS', group=g)
FB('L6', 'J1_GND', 'GND', group=g)
FB('L24', 'J1_GND', 'GND', group=g)
FB('L7', 'J1_DROP', 'DROP_BUS', group=g)
C('C28', '100p', 'TXRX_BUS', 'GND', 'puste pole jak w oryginale (czesci.DNP); miejsce na filtr linii TxRxD', g)
C('C31', '100p', 'DROP_BUS', 'GND', 'puste pole jak w oryginale (czesci.DNP); miejsce na filtr linii DROP', g)
C('C32', '100n/50V', 'D12V', 'GND', group=g)
R('R2', '10k', 'VCC', 'TXRX_BUS', 'podciągnięcie linii TxRxD', g)
R('R1', '10k', 'VCC', 'DROP_BUS', 'podciągnięcie linii DROP', 'protect')

# ---------------------------------------------------------------- ochrona linii komunikacji
g = 'protect'
D('D5', 'P4KE22CA', 'Diode_THT:D_DO-41_SOD81_P5.08mm_Vertical_KathodeUp', 'TXRX_BUS', 'GND',
  'NOWE: TVS dwukierunkowy na TxRxD (ESD, szpilki). Napięcie pracy 18 V (przewodzi od ok. 20 V), żeby 12-15 V '
  'z akumulatora podane omyłkowo na linię nie spaliło diody', 'protect', 'Device:D_TVS')
D('D6', 'P4KE22CA', 'Diode_THT:D_DO-41_SOD81_P5.08mm_Vertical_KathodeUp', 'DROP_BUS', 'GND',
  'NOWE: TVS dwukierunkowy na DROP (jak D5)', 'protect', 'Device:D_TVS')
R('R50', '100k', 'TXRX_BUS', 'RX_PIC',
  'NOWE: ogranicza prąd do RX (przy 30 V na linii 0,3 mA w diody ochronne PIC-a, dopuszczalne 20 mA). 100 kΩ, żeby '
  'PIC bez zasilania (J17, F4) nie obciążał linii danych', g)
R('R51', '100k', 'DROP_BUS', 'DROP_PIC', 'NOWE: jak R50, dla linii DROP (RA4)', g)
P('Q1', 'Transistor_FET:2N7000', '2N7000', FP_TO92, {'1': 'GND', '2': 'TX_INV', '3': 'Q1_D'},
  'ZMIANA: nadawanie przez tranzystor 60 V zamiast diody D3 wprost z nóżki TX', g)
R('R77', '100R', 'TXRX_BUS', 'Q1_D',
  'NOWE: ogranicza prąd Q1 do ok. 0,14 A, gdy na linii jest 12 V (źle wpięty kabel) w chwili nadawania; '
  'poziom niski na linii 0,1-0,45 V (zależnie od podciągnięcia w pilocie, nieznane; oryginał z diodą D3 dawał ok. 0,7 V)', g)
R('R71', '100k', 'TX_INV', 'GND', 'NOWE: tranzystor wyłączony, gdy brak 74HC14 w podstawce', g)
R('R52', '10k', 'VCC', 'TX_BUF', 'NOWE: wejście bramki nadawania w spoczynku wysoko (reset, brak PIC, PIC bez zasilania)', g)
P('Q2', 'Transistor_FET:2N7000', '2N7000', FP_TO92, {'1': 'TX_SRC', '2': 'VCC_U5', '3': 'TX_BUF'},
  'NOWE: klucz jak w konwerterze poziomów (bramka na zasilaniu PIC-a): TX niski ściąga wejście bramki; '
  'PIC bez zasilania (zworka J17, F4) nie może ściągnąć linii danych', g)
R('R69', '220R', 'TX_PIC', 'TX_SRC', 'NOWE: ochrona nóżki TX', g)
R('R53', '100k', 'TXRX_BUS', 'COM_SENSE',
  'NOWE: wejście CMOS 74HC14 diody LED aktywności (100 kΩ minimalizuje obciążenie linii przy wyłączonej płytce)', g)

# ---------------------------------------------------------------- serwis
g = 'service'
P('J6', 'Connector_Generic:Conn_01x06', 'ICSP', 'Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical',
  {'1': 'MCLR', '2': 'VCC', '3': 'GND', '4': 'PGD', '5': 'PGC', '6': None}, 'NOWE: programowanie PICkit', g)
P('J7', 'Connector_Generic:Conn_01x04', 'UART 5V', 'Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical',
  {'1': 'GND', '2': 'TXRX_BUS', '3': 'UART_TXIN', '4': 'DROP_BUS'},
  'NOWE: 1 GND, 2 do RX adaptera, 3 TX adaptera, 4 DROP', g)
D('D9', '1N4148', FP_DO35, 'UART_TXIN', 'TXRX_BUS', 'NOWE: K do TX adaptera, A do linii (jak w wątku forum)', g)
R('R54', '2k2', 'VCC', 'LED_PWR_A', 'NOWE', g)
D('D10', 'zielona 3mm', FP_LED, 'GND', 'LED_PWR_A', 'NOWE: LED „5V”', g, 'Device:LED')
R('R55', '4k7', 'COM_LED', 'LED_COM_A', 'NOWE', g)
D('D11', 'żółta 3mm', FP_LED, 'GND', 'LED_COM_A', 'NOWE: LED „COM”, miga przy rozmowie z pilotem', g, 'Device:LED')
R('R56', '4k7', 'RC4_LED', 'LED_RC4_A', 'NOWE (opcja)', g)
D('D12', 'czerwona 3mm', FP_LED, 'GND', 'LED_RC4_A', 'NOWE (opcja): LED na RC4', g, 'Device:LED')
for i, (net, name) in enumerate([('D12V', '12V'), ('VCC', '5V'), ('GND', 'GND'), ('GND', 'GND'),
                                 ('TXRX_BUS', 'TxRxD'), ('RX_PIC', 'RX'), ('TX_PIC', 'TX'), ('MCLR', 'MCLR'),
                                 ('MOT_EN', 'EN'), ('PWM_A', 'PWM-A'), ('PWM_B', 'PWM-B'),
                                 ('ENC_RB2', 'ENC-RB2'), ('ENC_RB3', 'ENC-RB3'), ('ENC_RB4', 'ENC-RB4'),
                                 ('ENC_RB5', 'ENC-RB5'), ('VMOT', 'VMOT')]):
    P(f'TP{i+1}', 'Connector:TestPoint', name, FP_TP, {'1': net}, 'NOWE: punkt testowy', g)

# ---------------------------------------------------------------- mikrokontroler
g = 'mcu'
P('U5', 'MCU_Microchip_PIC16:PIC16F886-IP', 'PIC16F886-I/SP', 'Package_DIP:DIP-28_W7.62mm_Socket',
  {'1': 'MCLR', '2': 'RA0_PIN', '3': 'RA1_PIN', '4': 'RA2_PIN', '5': 'RA3_PIN', '6': 'DROP_PIC', '7': None,
   '8': 'GND', '9': 'OSC1', '10': 'OSC2', '11': 'MOT_EN', '12': 'PWM_B', '13': 'PWM_A', '14': None,
   '15': 'RC4_LED', '16': None, '17': 'TX_PIC', '18': 'RX_PIC', '19': 'GND', '20': 'VCC_U5', '21': 'RB0_PD',
   '22': 'RB1_PD', '23': 'RB2_PIN', '24': 'RB3_PIN', '25': 'RB4_PIN', '26': 'RB5_PIN', '27': 'PGC', '28': 'PGD'},
  'ZMIANA: DIP-28 w podstawce; przypisanie nóżek 1:1 z oryginałem', g)
P('J17', 'Connector_Generic:Conn_01x02', 'ZW 5V PIC', 'Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical', {'1': 'VCC', '2': 'VCC_MCU'},
  'NOWE: zworka sekcji; zdjęta = PIC bez zasilania (linia danych pozostaje wolna: Q2, R50, R64-R67, R76)', g)
PTC('F4', 'MF-R010 (0,1 A)', 'VCC_MCU', 'VCC_U5', 'NOWE: chroni PIC włożony odwrotnie do podstawki', g)
C('C6', '100n', 'VCC_U5', 'GND', group=g)
R('R76', '2k2', 'VCC_U5', 'GND',
  'NOWE: rozładowuje zasilanie PIC-a po przecięciu J17 / zadziałaniu F4 (maks. prąd pasożytniczy z wejść 0,46 mA '
  'daje < 1 V na 2,2 kΩ, a mniejszy pobór prądu odciąża stabilizator U1)', g)
D('D15', 'BAT85', FP_DO35, 'MCLR_PU', 'VCC_U5',
  'NOWE: napięcie programowania (12 V) z PICkita nie wraca do linii 5 V', g, 'Device:D_Schottky')
R('R20', '10k', 'MCLR_PU', 'MCLR', group=g)
P('Y1', 'Device:Crystal', '20MHz', 'Crystal:Crystal_HC49-4H_Vertical', {'1': 'OSC1', '2': 'OSC2'},
  'ZMIANA: HC-49 przewlekany', g)
C('C7', '22p', 'OSC1', 'GND', group=g)
C('C8', '22p', 'OSC2', 'GND', group=g)
P('J8', 'Connector_Generic:Conn_02x03_Odd_Even', 'P4 JP1-JP3',
  'Connector_PinHeader_2.54mm:PinHeader_2x03_P2.54mm_Vertical',
  {'1': 'RA0_JP1', '2': 'GND', '3': 'RA1_JP2', '4': 'GND', '5': 'RA2_JP3', '6': 'GND'},
  'zworki jak P4 w oryginale (JP1 = RA0, JP2 = RA1, JP3 = RA2). Firmware (0x1185) wybiera nimi model montażu: '
  'przełożenia, impulsy na obrót i kierunek silnika (rozwarte 0x98, JP1 0x99, JP2 0x9A, JP3 0x9B); '
  'na obu oryginalnych płytkach tego teleskopu wszystkie ROZWARTE', g)
R('R10', '47k', 'VCC_U5', 'RA0_JP1', group=g)
R('R9', '47k', 'VCC_U5', 'RA1_JP2', group=g)
R('R8', '47k', 'VCC_U5', 'RA2_JP3', group=g)
R('R60', '1k', 'RA0_PIN', 'RA0_JP1', 'NOWE: ochrona, gdy zły firmware ustawi nóżkę jako wyjście przy założonej zworce', g)
R('R61', '1k', 'RA1_PIN', 'RA1_JP2', 'NOWE', g)
R('R62', '1k', 'RA2_PIN', 'RA2_JP3', 'NOWE', g)
R('R63', '1k', 'RA3_PIN', 'ALTAZ', 'NOWE', g)
R('R3', '10k', 'VCC_U5', 'ALTAZ', group=g)
P('J9', 'Connector_Generic:Conn_01x02', 'ALT/AZ', 'Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical',
  {'1': 'ALTAZ', '2': 'GND'}, 'ZMIANA: zworka zamiast R4 0 Ω; założona = RA3 niski = oś 2 = ALT (jak płytka z R4); zdjęta = oś 1 = AZ', g)
# firmware nie ustawia TRISB: RB0, RB1, RB6, RB7 są wejściami bez połączenia (w oryginale „wiszą”)
R('R90', '100k', 'RB0_PD', 'GND', 'NOWE: nieużywane wejście RB0 nie „wisi” (mniej zakłóceń i poboru prądu)', g)
R('R91', '100k', 'RB1_PD', 'GND', 'NOWE: nieużywane wejście RB1 nie „wisi”', g)
R('R92', '100k', 'PGC', 'GND', 'NOWE: RB6/PGC nie „wisi” bez programatora (PICkit ma własne 4,7 kΩ, nie przeszkadza)', g)
R('R93', '100k', 'PGD', 'GND', 'NOWE: RB7/PGD nie „wisi” bez programatora', g)
R('R64', '47k', 'ENC_RB2', 'RB2_PIN',
  'NOWE: ochrona przy złym firmware (nóżka jako wyjście); 47 kΩ, żeby 74HC14 nie zasilał PIC-a przez wejścia', g)
R('R65', '47k', 'ENC_RB3', 'RB3_PIN', 'NOWE', g)
R('R66', '47k', 'ENC_RB4', 'RB4_PIN', 'NOWE', g)
R('R67', '47k', 'ENC_RB5', 'RB5_PIN', 'NOWE', g)

# ---------------------------------------------------------------- sterownik silnika
g = 'motor'
P('U6', 'Driver_Motor:L293D', 'L293D', 'Package_DIP:DIP-16_W7.62mm_Socket',
  {'1': 'L293_EN', '2': 'IN1', '3': 'MOT_A', '4': 'GND', '5': 'GND', '6': 'MOT_B', '7': 'IN2', '8': 'VMOT',
   '9': 'GND', '10': 'GND', '11': None, '12': 'GND', '13': 'GND', '14': None, '15': 'GND', '16': 'VCC_U6'},
  'ZMIANA: L293D DIP-16 (wbudowane diody i zabezpieczenie termiczne); EN2, IN3, IN4 do GND jak w oryginale', g)
PTC('F7', 'MF-R020 (0,2 A)', 'VCC', 'VCC_U6', 'NOWE', g)
C('C11', '100n', 'VCC_U6', 'GND', group=g)
R('R68', '220R', 'MOT_EN', 'L293_EN', 'NOWE: ochrona nóżki RC0', g)
R('R72', '10k', 'L293_EN', 'GND', 'NOWE: silnik wyłączony, gdy PIC w resecie, brak PIC lub zły firmware', g)
R('R45', '220R', 'PWM_B', 'IN1', 'ZMIANA: 220 Ω zamiast 0 Ω (ochrona nóżki RC1/CCP2)', g)
R('R73', '10k', 'IN1', 'GND', 'NOWE', g)
R('R44', '220R', 'PWM_A', 'IN2', 'ZMIANA: 220 Ω zamiast 0 Ω (ochrona nóżki RC2/CCP1)', g)
R('R74', '10k', 'IN2', 'GND', 'NOWE', g)
P('J14', 'Connector_Generic:Conn_01x02', 'ZW SILNIK', 'Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical', {'1': 'D12V', '2': 'D12V_MOT'},
  'NOWE: zworka sekcji; zdjęta = silnik bez zasilania (bezpieczne testy reszty)', g)
PTC('F8', 'MF-R075 (0,75 A)', 'D12V_MOT', 'VMOT_F',
  'NOWE: zwarcie przewodów silnika lub zablokowany silnik; wartość dobrać po pomiarze prądu silnika', g)
FB('L2', 'VMOT_F', 'VMOT', group=g)
P('C9', 'Device:C_Polarized', '100u/50V', 'Capacitor_THT:CP_Radial_D8.0mm_P3.50mm', {'1': 'VMOT', '2': 'GND'},
  'ZMIANA: 50 V', g)
C('C10', '100n/50V', 'VMOT', 'GND', group=g)
C('C18', '100n/50V', 'MOT_A', 'MOT_B', 'puste pole jak w oryginale (czesci.DNP)', g)
FB('L13', 'MOT_B', 'MOTOR_1', group=g)
FB('L12', 'MOT_A', 'MOTOR_2', group=g)
P('J10', 'Connector_Generic:Conn_01x03', 'MOTOR', 'Connector_JST:JST_PH_B3B-PH-K_1x03_P2.00mm_Vertical',
  {'1': 'MOTOR_1', '2': None, '3': 'MOTOR_2'},
  'JST-PH 3-pin jak w oryginale (potwierdzone ze zdjęć IMG_1089/1094): pin 1 (kwadratowy, czarny) = L13/OUT2, '
  'pin 3 (okrągły, czerwony) = L12/OUT1', g)

# ---------------------------------------------------------------- enkodery
g = 'encoder'
P('J16', 'Connector_Generic:Conn_01x02', 'ZW 5V ENK', 'Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical', {'1': 'VCC', '2': 'VCC_ENCS'},
  'NOWE: zworka sekcji; zdjęta = enkodery (czujniki, LM2902) bez zasilania; 74HC14 zostaje zasilony (nadawanie)', g)
PTC('F9', 'MF-R020 (0,2 A)', 'VCC_ENCS', 'VCC_ENC',
  'NOWE: zasilanie czujników; zwarcie w kablu czujnika lub wtyk silnika w złym złączu nie położy 5 V', g)
P('J11', 'Connector_Generic:Conn_01x04', 'MOTOR-IR', 'Connector_JST:JST_PH_B4B-PH-K_1x04_P2.00mm_Vertical',
  {'1': 'MIR_1', '2': 'MIR_2', '3': 'MIR_3', '4': 'MIR_4'}, 'enkoder silnika', g)
FB('L18', 'MIR_1', 'VCC_ENC', group=g)
FB('L19', 'MIR_2', 'GND', group=g)
FB('L20', 'MIR_3', 'ENC_M_A', group=g)
FB('L21', 'MIR_4', 'ENC_M_B', group=g)
C('C22', '100n', 'VCC_ENC', 'GND', group=g)
P('J12', 'Connector_Generic:Conn_01x04', 'AXIS-IR', 'Connector_JST:JST_PH_B4B-PH-K_1x04_P2.00mm_Vertical',
  {'1': 'AIR_1', '2': 'AIR_2', '3': 'AIR_3', '4': 'AIR_4'}, 'enkoder osi (płytka DOBGT-F00-034)', g)
FB('L14', 'AIR_1', 'VCC_ENC', group=g)
FB('L15', 'AIR_2', 'GND', group=g)
FB('L16', 'AIR_3', 'ENC_A_A', group=g)
FB('L17', 'AIR_4', 'ENC_A_B', group=g)
C('C23', '100n', 'VCC_ENC', 'GND', group=g)
R('R30', '1k', 'ENC_M_A', 'GND', group=g)
C('C25', '1n', 'ENC_M_A', 'GND', 'wartość oryginału nieznana – zmierzyć!', g)
R('R36', '1k', 'ENC_M_B', 'GND', group=g)
C('C26', '1n', 'ENC_M_B', 'GND', 'wartość oryginału nieznana – zmierzyć!', g)
R('R39', '1k', 'ENC_A_A', 'GND', group=g)
C('C29', '1n', 'ENC_A_A', 'GND', 'wartość oryginału nieznana – zmierzyć!', g)
R('R33', '1k', 'ENC_A_B', 'GND', group=g)
C('C30', '1n', 'ENC_A_B', 'GND', 'wartość oryginału nieznana – zmierzyć!', g)
# LM2902: wzmacniacze nieodwracające ×11 jak w oryginale: 10k z wyjścia na wejście (−), 1k z wejścia (−) do masy
# (schemat z forum ma 1k z wyjścia do masy, czyli wzmocnienie 1; pilnuje tego verify.py).
# R5, R6, R7, R11 (obejścia wzmacniaczy, gdyby U7 nie było) nieobsadzone jak w oryginale (czesci.DNP).
# Kanały i bramki jak na oryginalnej płytce: MOTOR-IR 3 -> B -> RB4, MOTOR-IR 4 -> A -> RB3,
# AXIS-IR 3 -> D -> RB2, AXIS-IR 4 -> C -> RB5 (pilnuje tego verify.py)
P('U7', 'Amplifier_Operational:LM2902', 'LM2902N', 'Package_DIP:DIP-14_W7.62mm_Socket',
  {'1': 'OUTA', '2': 'INA_N', '3': 'ENC_M_B',
   '7': 'OUTB', '6': 'INB_N', '5': 'ENC_M_A',
   '8': 'OUTC', '9': 'INC_N', '10': 'ENC_A_B',
   '14': 'OUTD', '13': 'IND_N', '12': 'ENC_A_A',
   '4': 'VCC_U7', '11': 'GND'}, 'ZMIANA: LM2902 (−40…125 °C, ten sam układ nóżek co LM324; teleskop pracuje na mrozie), DIP-14 w podstawce', g)
PTC('F5', 'MF-R010 (0,1 A)', 'VCC_ENCS', 'VCC_U7', 'NOWE: chroni LM324 włożony odwrotnie', g)
R('R32', '10k', 'INA_N', 'OUTA', group=g); R('R31', '1k', 'INA_N', 'GND', group=g); R('R5', '1k', 'OUTA', 'ENC_M_B', group=g)
R('R38', '10k', 'INB_N', 'OUTB', group=g); R('R37', '1k', 'INB_N', 'GND', group=g); R('R7', '1k', 'OUTB', 'ENC_M_A', group=g)
R('R35', '10k', 'INC_N', 'OUTC', group=g); R('R34', '1k', 'INC_N', 'GND', group=g); R('R6', '1k', 'OUTC', 'ENC_A_B', group=g)
R('R41', '10k', 'IND_N', 'OUTD', group=g); R('R40', '1k', 'IND_N', 'GND', group=g); R('R11', '1k', 'OUTD', 'ENC_A_A', group=g)
C('C21', '100n', 'VCC_U7', 'GND', group=g)
# 74HC14: 4 bramki enkoderów jak w oryginale + 2 wolne (A2, A3) do nadawania i LED aktywności
P('U8', '74xx:74HC14', '74HC14', 'Package_DIP:DIP-14_W7.62mm_Socket',
  {'1': 'OUTB', '2': 'ENC_RB4', '9': 'OUTD', '8': 'ENC_RB2', '11': 'OUTA', '10': 'ENC_RB3',
   '13': 'OUTC', '12': 'ENC_RB5', '3': 'TX_BUF', '4': 'TX_INV', '5': 'COM_SENSE', '6': 'COM_LED',
   '14': 'VCC_U8', '7': 'GND'}, 'ZMIANA: DIP-14; bramki 2 i 3 (w oryginale nieużywane, wejścia 3 i 5 spięte z RB5 i RB3) użyte do TX i LED', g)
PTC('F6', 'MF-R010 (0,1 A)', 'VCC', 'VCC_U8',
    'NOWE: chroni 74HC14 włożony odwrotnie; zasilanie wprost z 5 V (nie przez J16), bo przez U8 idzie nadawanie', g)
C('C27', '100n', 'VCC_U8', 'GND', group=g)

# ---------------------------------------------------------------- diagnostyka (NOWE)
g = 'diag'
for i, (net, lbl, col, rv) in enumerate([('VMOT', '12V SILNIK', 'zielona', '4k7'), ('D12V_OUT', '12V WYJ', 'zielona', '4k7'),
                                         ('VCC_U5', '5V PIC', 'zielona', '4k7'), ('VCC_ENCS', '5V ENK', 'zielona', '4k7')]):
    R(f'R{80+i}', rv, net, f'LED_S{i+1}_A', f'NOWE: LED zasilania sekcji „{lbl}”', g)
    D(f'D{21+i}', f'{col} 3mm', FP_LED, 'GND', f'LED_S{i+1}_A',
      f'NOWE: LED „{lbl}”; zgaszona = zdjęta zworka albo zadziałał bezpiecznik sekcji', g, 'Device:LED')
R('R84', '2k2', 'MOT_A', 'LED_MOT', 'NOWE: diody kierunku silnika', g)
D('D25', 'czerwona 3mm', FP_LED, 'MOT_B', 'LED_MOT', 'NOWE: LED „SILNIK →”, świeci przy obrocie w jedną stronę', g, 'Device:LED')
D('D26', 'zielona 3mm', FP_LED, 'LED_MOT', 'MOT_B', 'NOWE: LED „SILNIK ←”, świeci przy obrocie w drugą stronę', g, 'Device:LED')
for i, net in enumerate(['ENC_RB2', 'ENC_RB3', 'ENC_RB4', 'ENC_RB5']):
    R(f'R{85+i}', '4k7', net, f'LED_E{i+1}_A', 'NOWE', g)
    D(f'D{27+i}', 'żółta 3mm', FP_LED, 'GND', f'LED_E{i+1}_A',
      f'NOWE: LED enkodera ({net[-3:]}); miga przy obrocie = czujnik działa', g, 'Device:LED')

# ---------------------------------------------------------------- mechanika
for i in range(4):
    P(f'H{i+1}', 'Mechanical:MountingHole', 'M3', 'MountingHole:MountingHole_3.2mm_M3', {}, 'otwór montażowy', 'mech')

# sieci wymagające flagi zasilania w ERC (zasilane przez elementy pasywne)
PWR_FLAGS = ['GND', 'D12V', 'VMOT', 'PWR_IN', 'VCC', 'VCC_U5', 'VCC_U6', 'VCC_U7', 'VCC_U8']
