"""Elementy SMD: PARTS4 = produkowana płytka (mc004r/smd_4layer/); PARTS = krok pośredni (bez zmian wariantu 4-warstwowego).

Te same elementy, połączenia i zabezpieczenia co netlist.py; inne obudowy (SMD 0805/1206, SOIC, SMA/SMB, DPAK)
i kilka zmian wynikających z braku miejsca:
- L293D DIP-16 -> L293DD SO-20 (jak w oryginale; inne numery nóżek, symbol w lib/MC004R.kicad_sym),
- 2N7000 TO-92 -> 2N7002 SOT-23 (inne numery nóżek),
- wymienny bezpiecznik samochodowy ATO -> bezpiecznik SMD 1206 5 A (Bourns SF-1206F500-2, 32 V, wyłącza 50 A),
- ferryty w torze prądowym (L1-L4, L6, L12, L13, L22, L24): 120 Ω / 3 A / 30 mΩ zamiast 600 Ω / 1,5 A / 250 mΩ,
- PTC układów scalonych o mniejszej rezystancji (F4-F6 0,2 A, F7 0,5 A): w SMD nie da się wlutować układu odwrotnie,
  a 15 Ω bezpiecznika 0,1 A dawało niepotrzebny spadek napięcia,
- ALT/AZ (J9): listwa SMD 1x3 z wyjmowaną zworką (1-2 = ALT, 2-3 = AZ / parking),
- zworki zasilania -> zworki lutowane (SolderJumper, domyślnie zwarte; przeciąć = rozłączyć),
- P4 (JP1-JP3) -> trzy zworki lutowane, domyślnie rozwarte,
- złącza kabli JST-PH kątowe od spodu na krawędziach, jak w oryginale; gniazda RJ/DC od spodu, PIONOWE
  (On-Shore PJ012-8P8CX i PJ012-6P6CX, Same Sky PJ-006A; footprinty RJ12 i DC własne: lib/MC004R.pretty),
- listwy ICSP/UART SMD (Amphenol 95293, footprint Pin1Right),
- punkty testowe jako pola SMD 1 mm.
"""
import copy
import netlist as NL

R0805 = 'Resistor_SMD:R_0805_2012Metric'
C0805 = 'Capacitor_SMD:C_0805_2012Metric'
L0805 = 'Inductor_SMD:L_0805_2012Metric'
FP = {
    'Device:R': R0805, 'Device:C': C0805, 'Device:FerriteBead': L0805,
    'Device:LED': 'LED_SMD:LED_0805_2012Metric',
    'Connector:TestPoint': 'TestPoint:TestPoint_Pad_D1.0mm',
}
BY_REF = {
    'U5': 'Package_SO:SOIC-28W_7.5x17.9mm_P1.27mm',
    'U7': 'Package_SO:SOIC-14_3.9x8.7mm_P1.27mm', 'U8': 'Package_SO:SOIC-14_3.9x8.7mm_P1.27mm',
    'U1': 'Package_TO_SOT_SMD:TO-252-2',
    'Y1': 'Crystal:Crystal_SMD_HC49-SD',
    'C1': 'Capacitor_SMD:CP_Elec_6.3x7.7', 'C9': 'Capacitor_SMD:CP_Elec_8x10',
    'C3': 'Capacitor_SMD:C_1206_3216Metric',
    'D1': 'Diode_SMD:D_SMB', 'D4': 'Diode_SMD:D_SMB', 'D16': 'Diode_SMD:D_SMA', 'D17': 'Diode_SMD:D_SMA',
    'D5': 'Diode_SMD:D_SMA', 'D6': 'Diode_SMD:D_SMA',
    'F1': 'Fuse:Fuse_1812_4532Metric', 'F3': 'Fuse:Fuse_1812_4532Metric', 'F8': 'Fuse:Fuse_1812_4532Metric',
    'F10': 'Fuse:Fuse_1206_3216Metric',
    # gniazda PIONOWE (otwór prostopadle do płytki) jak w oryginale; pola RJ identyczne z wersjami poziomymi
    'J2': 'MC004R:BarrelJack_SameSky_PJ-006A_Vertical',
    'J4': 'MC004R:RJ12_OST_PJ012-6P6CX_Vertical',
    'J5': 'Connector_RJ:RJ45_OST_PJ012-8P8CX_Vertical',
    'J10': 'Connector_JST:JST_PH_S3B-PH-K_1x03_P2.00mm_Horizontal',
    'J3': 'Connector_JST:JST_PH_S2B-PH-K_1x02_P2.00mm_Horizontal',
    'J11': 'Connector_JST:JST_PH_S4B-PH-K_1x04_P2.00mm_Horizontal',
    'J12': 'Connector_JST:JST_PH_S4B-PH-K_1x04_P2.00mm_Horizontal',
    # Amphenol 95293-401AxxLF: pola naprzemiennie, pierwsze po PRAWEJ patrząc wzdłuż listwy w dół (rysunek producenta)
    'J6': 'Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical_SMD_Pin1Right',   # ICSP (PICkit)
    'J7': 'Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical_SMD_Pin1Right',   # UART
}
POWER_BEADS = ('L1', 'L2', 'L3', 'L4', 'L6', 'L12', 'L13', 'L22', 'L24')     # tor 12 V, silnik i powrót masy
VALUE = {'D1': 'SS34', 'D4': 'SMBJ18A', 'D16': 'SMAJ6.0A', 'D17': 'S1M', 'D5': 'SMAJ18CA', 'D6': 'SMAJ18CA',
         'D15': 'BAT54', 'D9': '1N4148W',
         'C1': '47u/50V', 'C9': '100u/50V', 'C3': '10u/50V 1206', 'F10': 'SF-1206F500 (5 A)',
         'F1': 'PTC 1812 2,0 A', 'F3': 'PTC 1812 1,5 A', 'F8': 'PTC 1812 0,75 A', 'U7': 'LM2902D', 'U8': '74HC14D',
         'F4': 'PTC 1206 0,2 A', 'F5': 'PTC 1206 0,2 A', 'F6': 'PTC 1206 0,2 A', 'F7': 'PTC 1206 0,5 A',
         **{r: 'ferryt mocy 120R 0805' for r in POWER_BEADS},
         'U5': 'PIC16F886-I/SO', 'U1': 'L78M05ABDT (-40 C)'}
BY_VALUE = {'zielona 3mm': 'zielona 0805', 'żółta 3mm': 'żółta 0805', 'czerwona 3mm': 'czerwona 0805',
            'ferryt osiowy': 'ferryt 600R 0805', 'MF-R010 (0,1 A)': 'PTC 1206 0,1 A', 'MF-R020 (0,2 A)': 'PTC 1206 0,2 A',
            'MF-R050 (0,5 A)': 'PTC 1206 0,5 A'}
SOLDER_JUMPERS = {'J13', 'J14', 'J15', 'J16', 'J17'}      # J9 (ALT/AZ) = listwa 1x2 z wyjmowaną zworką


def convert():
    out = []
    for p in NL.PARTS:
        q = copy.deepcopy(p)
        if q['ref'] in BY_REF:
            q['fp'] = BY_REF[q['ref']]
        elif q['lib'] in FP:
            q['fp'] = FP[q['lib']]
        elif q['lib'] == 'Device:Polyfuse':
            q['fp'] = 'Fuse:Fuse_1206_3216Metric'
        elif q['lib'] in ('Device:D', 'Device:D_Schottky'):
            q['fp'] = 'Diode_SMD:D_SOD-123'
        q['value'] = VALUE.get(q['ref'], BY_VALUE.get(q['value'], q['value']))
        if q['ref'] in SOLDER_JUMPERS:
            q['lib'] = 'Jumper:SolderJumper_2_Bridged'
            q['fp'] = 'Jumper:SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm'
            q['note'] = (q['note'] + '; zworka lutowana: zwarta fabrycznie, przeciąć ścieżkę = rozłączyć').strip('; ')
            if q['ref'] == 'J9_nieuzywane':
                q['note'] = 'ALT/AZ: zwarta (fabrycznie) = RA3 niski = oś 2 = ALT (jak płytka z R4); przecięta = oś 1 = AZ'
        if q['ref'] == 'J9':                       # listwa SMD 1x3 (ta sama seria co J6/J7), pin 3 wolny = parking zworki
            q['lib'] = 'Connector_Generic:Conn_01x03'
            q['fp'] = 'Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical_SMD_Pin1Right'
            q['pins'] = {'1': p['pins']['1'], '2': p['pins']['2'], '3': None}
            q['note'] = ('ALT/AZ: listwa 1x3 SMD z wyjmowaną zworką. Zworka na pinach 1-2 = RA3 niski = oś 2 = ALT; '
                         'zworka na pinach 2-3 (pin 3 wolny, miejsce do przechowania) albo zdjęta = oś 1 = AZ')
        if q['ref'] in ('Q1', 'Q2'):               # 2N7002: 1 G, 2 S, 3 D
            q['lib'], q['value'], q['fp'] = 'Transistor_FET:2N7002', '2N7002', 'Package_TO_SOT_SMD:SOT-23'
            q['pins'] = {'1': p['pins']['2'], '2': p['pins']['1'], '3': p['pins']['3']}
        if q['ref'] == 'U6':                       # L293DD SO-20 (nóżki wg noty ST)
            q['lib'], q['value'], q['fp'] = 'MC004R:L293DD', 'L293DD', 'Package_SO:SOIC-20W_7.5x12.8mm_P1.27mm'
            q['note'] = 'L293DD SO-20 jak w oryginale; nóżki GND 4-7 i 14-17 odprowadzają ciepło do miedzi'
            o = p['pins']
            q['pins'] = {'1': o['1'], '2': o['2'], '3': o['3'], '4': 'GND', '5': 'GND', '6': 'GND', '7': 'GND',
                         '8': o['6'], '9': o['7'], '10': o['8'], '11': 'GND', '12': 'GND', '13': None,
                         '14': 'GND', '15': 'GND', '16': 'GND', '17': 'GND', '18': None, '19': 'GND', '20': o['16']}
        if q['ref'] == 'J8':                       # P4 (JP1-JP3) -> 3 zworki lutowane, domyślnie rozwarte
            for ref, pin, jp in (('JP1', '1', 'JP1 (RA0)'), ('JP2', '3', 'JP2 (RA1)'), ('JP3', '5', 'JP3 (RA2)')):
                out.append(dict(ref=ref, lib='Jumper:SolderJumper_2_Open',
                                value=jp, fp='Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm',
                                pins={'1': p['pins'][pin], '2': 'GND'}, group=p['group'],
                                note=f'zworka P4 {jp}: zalutować = założona zworka; zmienia model montażu (przełożenia, kierunek)'))
            continue
        out.append(q)
    return out


PARTS = convert()
PWR_FLAGS = NL.PWR_FLAGS


def convert4():
    """Wariant 4-warstwowy (rozmiar oryginału): C1 elektrolit 6,3 mm -> ceramiczny 1210 (mniej miejsca,
    lepszy na mrozie; 7805 wymaga na wejściu tylko 0,33 uF)."""
    out = copy.deepcopy(PARTS)
    for q in out:
        if q['ref'] == 'C1':
            q['lib'], q['value'], q['fp'] = 'Device:C', '10u/50V X7R', 'Capacitor_SMD:C_1210_3225Metric'
            q['note'] = (q.get('note', '') + '; wariant 4 warstwy: ceramiczny 1210 zamiast elektrolitu').strip('; ')
            q['pins'] = {'1': q['pins']['1'], '2': q['pins']['2']}
    return out


def add_order_fields(parts):
    """Pola LCSC i MPN (części z czesci.py, zamówienie PCBWay) + oznaczenie pól celowo nieobsadzonych (DNP)."""
    import czesci as J
    for q in parts:
        q['dnp'] = q['ref'] in J.DNP
        if q['dnp']:
            q['fields'] = {'LCSC': '', 'MPN': '', 'Montaz': 'DNP: ' + J.ascii_only(J.DNP[q['ref']])}
        elif q['value'] in J.LCSC:
            lc, mpn = J.LCSC[q['value']]
            q['fields'] = {'LCSC': lc, 'MPN': mpn, 'Montaz': 'PCBWay'}
    return parts


PARTS4 = add_order_fields(convert4())
