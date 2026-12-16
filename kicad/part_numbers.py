"""Parts tables of both boards: value -> LCSC number and manufacturer part (LCSC: the SMD board, LCSC_THT: the THT board).

Used by export_assembly.py (BOM for PCBWay; LCSC as the preferred supplier), netlist_smd.py and netlist_tht.py (hidden
LCSC / MPN fields in the schematic, with_order_fields) and check_bom.py. SMD numbers checked on lcsc.com on 2026-11-19/20
and 2026-11-26 (SMAJ18CA, PTC 2.0 A and 1.5 A, 5 A fuse, power ferrite); THT numbers on 2026-12-16 (NOT_CHECKED_THT lists
what could not be confirmed); stock levels change.
(Formerly export_jlcpcb.py; the JLCPCB packages were retired on 2026-11-26.)
"""
import copy
import re

# value -> (LCSC, manufacturer description); checked on the product pages / LCSC search results
LCSC = {
    '10k': ('C17414', 'UNI-ROYAL 0805W8F1002T5E'), '1k': ('C17513', 'UNI-ROYAL 0805W8F1001T5E'),
    '4k7': ('C17673', 'UNI-ROYAL 0805W8F4701T5E'), '100k': ('C149504', 'UNI-ROYAL 0805W8F1003T5E'),
    '220R': ('C17557', 'UNI-ROYAL 0805W8F2200T5E'), '100R': ('C17408', 'UNI-ROYAL 0805W8F1000T5E'), '2k2': ('C17520', 'UNI-ROYAL 0805W8F2201T5E'),
    '47k': ('C17713', 'UNI-ROYAL 0805W8F4702T5E'), '470R': ('C17710', 'UNI-ROYAL 0805W8F4700T5E'),
    '100n': ('C49678', 'YAGEO CC0805KRX7R9BB104 50V X7R'), '100n/50V': ('C49678', 'YAGEO CC0805KRX7R9BB104 50V X7R'),
    '100p': ('C1790', 'Samsung CL21C101JBANNNC C0G'), '22p': ('C1804', 'Samsung CL21C220JBANNNC C0G'),
    '1n': ('C51210', 'Samsung CL21B102KBANNNC X7R 50V'),
    '10u/50V 1206': ('C13585', 'Samsung CL31A106KBHNNNE 10uF 50V 1206'),
    '10u/50V X7R': ('C116808', 'FH 1210B106K500NT 10uF 50V X7R 1210'),
    '100u/50V': ('C72480', 'ROQANG RVT1H101M0810 100uF 50V -40..105C'),
    'green 0805': ('C2297', 'KENTO KT-0805G'), 'yellow 0805': ('C2296', 'KENTO KT-0805Y'),
    'red 0805': ('C84256', 'NATIONSTAR NCD0805R1'),
    'ferrite 600R 0805': ('C21286', 'FH CBW201209U601T 600R@100MHz 1.5A'),
    'power ferrite 120R 0805': ('C79382', 'muRata BLM21PG121SN1D 120R@100MHz 3A 30mR'),
    'BAT54': ('C549277', 'Nexperia BAT54GWJ SOD-123'), '1N4148W': ('C81598', 'ST(Semtech) 1N4148W SOD-123'),
    'SS34': ('C908684', 'GOODWORK SS34-SMB'), 'SMBJ18A': ('C10212', 'RUILON SMBJ18A SMB 600W uni'),
    'SMAJ18CA': ('C316047', 'BORN SMAJ18CA bidirectional 18V'), 'SMAJ6.0A': ('C364284', 'MDD SMAJ6.0A'), 'S1M': ('C232826', 'onsemi S1M'),
    '2N7002': ('C8545', 'JSCJ 2N7002 SOT-23'),
    '74HC14D': ('C5605', 'Nexperia 74HC14D,653'), 'LM2902D': ('C350545', 'TI LM2902DR -40..125C'),
    'L293DD': ('C2973803', 'HGSEMI L293DDM/TR SOP-20W -20..85C, pin-compatible with ST L293DD'), 'PIC16F886-I/SO': ('C40447', 'Microchip PIC16F886-I/SO'),
    'L78M05ABDT (-40 C)': ('C58069', 'ST L78M05ABDT-TR DPAK -40..125C'),
    '20MHz': ('C27194', 'YXC X49SM20MSD2SC HC-49SMD 20pF'),
    'SF-1206F500 (5 A)': ('C48332', 'Bourns SF-1206F500-2 5A 32V'),
    'PTC 1206 0,1 A': ('C220143', 'FUZETEC FSMD010-1206-R 60V'), 'PTC 1206 0,2 A': ('C220145', 'FUZETEC FSMD020-1206-R 30V'),
    'PTC 1206 0,5 A': ('C883126', 'BHFUSE BSMD1206-050-30V'),
    'PTC 1812 2,0 A': ('C434887', 'RUILON SMD1812P200TF/24 24V'),
    'PTC 1812 1,5 A': ('C32404', 'RUILON SMD1812P150TF/24 24V'),
    'PTC 1812 0,75 A': ('C209726', 'PTTC SMD1812P075TF/24 24V'),
    'ON/OFF': ('C173752', 'JST S2B-PH-K-S(LF)(SN)'), 'MOTOR': ('C157929', 'JST S3B-PH-K-S(LF)(SN)'),
    'MOTOR-IR': ('C157926', 'JST S4B-PH-K-S(LF)(SN)'), 'AXIS-IR': ('C157926', 'JST S4B-PH-K-S(LF)(SN)'),
}

EN = {
    'green 3mm': 'LED green 3mm', 'yellow 3mm': 'LED yellow 3mm', 'red 3mm': 'LED red 3mm',
    'green 0805': 'LED green 0805', 'yellow 0805': 'LED yellow 0805', 'red 0805': 'LED red 0805',
    'axial ferrite': 'Ferrite bead axial 600R', 'ferrite 600R 0805': 'Ferrite bead 600R 0805',
    'PTC 1206 0,1 A': 'PTC resettable fuse 0.1A 1206', 'PTC 1206 0,2 A': 'PTC resettable fuse 0.2A 1206',
    'PTC 1206 0,5 A': 'PTC resettable fuse 0.5A 1206', 'PTC 1812 2,0 A': 'PTC resettable fuse 2.0A 1812',
    'PTC 1812 1,5 A': 'PTC resettable fuse 1.5A 1812', 'power ferrite 120R 0805': 'Power ferrite bead 120R 3A 0805',
    'PTC 1812 0,75 A': 'PTC resettable fuse 0.75A 1812',
    'MF-R010 (0,1 A)': 'PTC resettable fuse 0.1A radial', 'MF-R020 (0,2 A)': 'PTC resettable fuse 0.2A radial',
    'MF-R050 (0,5 A)': 'PTC resettable fuse 0.5A radial', 'MF-R075 (0,75 A)': 'PTC resettable fuse 0.75A radial',
    'MF-R160 (1,6 A)': 'PTC resettable fuse 1.6A radial', 'MF-R185 (1,85 A)': 'PTC resettable fuse 1.85A radial',
    'power ferrite 3A axial': 'Power ferrite bead 600R 3A axial',
    'SF-1206F500 (5 A)': 'Fuse 5A fast 1206', 'ATO 5A': 'ATO blade fuse holder (5A fuse: separate line)',
    'L78M05ABDT (-40 C)': '5V regulator L78M05ABDT', 'L7805': '5V regulator L7805ABV',
    'JMP 5V': 'Jumper header 1x2 (5V)', 'JMP 12V OUT': 'Jumper header 1x2 (12V OUT)',
    'JMP MOTOR': 'Jumper header 1x2 (MOTOR)', 'JMP 5V PIC': 'Jumper header 1x2 (5V PIC)',
    'JMP 5V ENC': 'Jumper header 1x2 (5V ENCODER)', 'ALT/AZ': 'Pin header 1x3 (ALT/AZ)',
    'P4 JP1-JP3': 'Pin header 2x3 (P4)', 'UART 5V': 'Pin header 1x4 (UART)', 'ICSP': 'Pin header 1x6 (ICSP)',
    'ON/OFF': 'JST PH 2-pin (ON/OFF switch)', 'MOTOR': 'JST PH 3-pin (MOTOR)',
    'MOTOR-IR': 'JST PH 4-pin (encoder)', 'AXIS-IR': 'JST PH 4-pin (encoder)',
    'HC': 'RJ12 6P6C jack (hand controller)', 'AZ MOTOR': 'RJ45 8P8C jack', 'DC 12V 5.5/2.1': 'DC jack 5.5x2.0mm vertical (for 5.5x2.1mm plug)',
    '10u/50V X7R': '10uF 50V X7R', '10u/50V 1206': '10uF 50V', '10u/50V': '10uF 50V', '47u/50V': '47uF 50V',
    '100u/50V': '100uF 50V', '100n': '100nF', '100n/50V': '100nF', '1n': '1nF', '22p': '22pF', '100p': '100pF',
    '20MHz': 'Crystal 20MHz',
    # semiconductors: type + name
    'S1M': 'Rectifier diode S1M 1A 1000V', '1N4007': 'Rectifier diode 1N4007 1A 1000V',
    'SS34': 'Schottky diode SS34 3A 40V', '1N5822': 'Schottky diode 1N5822 3A 40V',
    'BAT54': 'Schottky diode BAT54', 'BAT85': 'Schottky diode BAT85',
    '1N4148W': 'Switching diode 1N4148W', '1N4148': 'Switching diode 1N4148',
    'SMAJ18CA': 'TVS diode SMAJ18CA bidirectional', 'P4KE22CA': 'TVS diode P4KE22CA bidirectional',
    'SMAJ6.0A': 'TVS diode SMAJ6.0A unidirectional', 'P6KE6.8A': 'TVS diode P6KE6.8A unidirectional',
    'SMBJ18A': 'TVS diode SMBJ18A unidirectional', 'P6KE22A': 'TVS diode P6KE22A unidirectional',
    '2N7002': 'N-MOSFET 2N7002', '2N7000': 'N-MOSFET 2N7000',
    'LM2902D': 'Quad op-amp LM2902', 'LM2902N': 'Quad op-amp LM2902',
    '74HC14D': 'Hex Schmitt inverter 74HC14', '74HC14': 'Hex Schmitt inverter 74HC14',
    'L293DD': 'Motor driver L293DD', 'L293D': 'Motor driver L293D',
    'PIC16F886-I/SO': 'Microcontroller PIC16F886-I/SO', 'PIC16F886-I/SP': 'Microcontroller PIC16F886-I/SP',
}


def en(val):
    """Value description for the factory staff: in English, decimal point, no Polish letters."""
    if val in EN:
        return EN[val]
    m = re.fullmatch(r'(\d+)([RkM])(\d*)', val)
    if m:                                         # 4k7 -> 4.7k, 220R -> 220 ohm
        a, u, d = m.groups()
        return f'Resistor {a}{"." + d if d else ""}{" ohm" if u == "R" else u}'
    return ascii_only(val)


PL = str.maketrans('ąćęłńóśźżĄĆĘŁŃÓŚŹŻ', 'acelnoszzACELNOSZZ')


def ascii_only(text):
    """Files for the factory are ASCII only: Polish letters in a CSV are often read as garbage."""
    return text.translate(PL).encode('ascii', 'replace').decode()

# pads left empty, as on the original boards (reference -> reason)
DNP = {
    'C18': 'a capacitor across the L293 outputs only heats it at 19.5 kHz PWM',
    **{ref: 'LM2902 amplifier bypass, needed only without U7' for ref in ('R5', 'R6', 'R7', 'R11')},
    'C28': 'TxRxD line filter, empty on the original',
    'C31': 'DROP line filter, empty on the original',
}
# jacks of both boards: no LCSC number (PCBWay buys them by manufacturer part number, e.g. Digi-Key / Mouser)
JACKS = {
    'DC 12V 5.5/2.1': ('', 'SameSky(CUI) PJ-006A DC jack 5.5x2.0mm pin (mates with 5.5x2.1mm plug) VERTICAL, height 13.2mm'),
    'HC': ('', 'On-Shore PJ012-6P6CX RJ12 6P6C jack VERTICAL (top entry), unshielded, height 16.4mm'),
    'AZ MOTOR': ('', 'On-Shore PJ012-8P8CX RJ45 8P8C jack VERTICAL (top entry), unshielded, height 16.4mm'),
}
LCSC.update({
    **JACKS,
    'UART 5V': ('', 'Amphenol 95293-401A04LF 1x4 SMD pin header'),
    'ALT/AZ': ('', 'Amphenol 95293-401A03LF 1x3 SMD pin header (optional 2.54mm jumper shunt e.g. LCSC C132448, see ASSEMBLY_NOTES item 4)'),
    'ICSP': ('C178297', 'Amphenol 95293-401A06LF 1x6 SMD pin header'),
})
NO_PART = ('TestPoint', 'MountingHole', 'SolderJumper')     # bare copper pads

# THT board: value from netlist.py -> (LCSC or '' when PCBWay buys by manufacturer part, manufacturer part and description)
LCSC_THT = {
    '10k': ('C57436', 'UNI-ROYAL MFR0W4F1002A50 0.25W 1%'), '1k': ('C57435', 'UNI-ROYAL MFR0W4F1001A50 0.25W 1%'),
    '4k7': ('C57204', 'UNI-ROYAL MFR0W4F4701A50 0.25W 1%'), '220R': ('C57439', 'UNI-ROYAL MFR0W4F2200A50 0.25W 1%'),
    '100R': ('C57438', 'UNI-ROYAL MFR0W4F1000A50 0.25W 1%'), '2k2': ('C176489', 'YAGEO MFR-25JT-52-2K2 0.25W 5%'),
    '47k': ('C410613', 'TyoHM RN1/4W-47K 0.25W 1%'), '100k': ('C119369', 'CCO MF1/4W-100K 0.25W 1%'),
    '100n': ('C84772', 'FH CT4-0805B104K500F3 X7R 50V P5.08'), '100n/50V': ('C84772', 'FH CT4-0805B104K500F3 X7R 50V P5.08'),
    '1n': ('C5632431', 'KNSCHA 178MU0007 1nF X7R 50V P5.08'),
    '22p': ('', 'KEMET C322C220J2G5TA 22pF 200V C0G radial P5.08'),
    '10u/50V X7R': ('', 'TDK FG20X7R1H106KRT06 10uF 50V X7R radial P5.0, -55..125C (Digi-Key)'),
    '10u/50V': ('C46867109', 'Econd 10UF50VC110GL 10uF 50V 5x11 P2.0 -40..105C'),
    '100u/50V': ('C116229', 'Nichicon UHE1H101MPD 100uF 50V 8x11.5 P3.5 -40..105C'),
    '20MHz': ('C2842311', 'HCI X49ST2-20.000-F20JGDT HC-49S 20pF -40..85C'),
    '1N4007': ('C2457', 'MDD 1N4007G DO-41'), '1N4148': ('C258182', 'onsemi 1N4148 DO-35'),
    '1N5822': ('C2476', 'MDD 1N5822 DO-201AD'), 'BAT85': ('C134301', 'Nexperia BAT85,133 DO-34'),
    'P6KE22A': ('C1974964', 'Littelfuse P6KE22A DO-15'), 'P6KE6.8A': ('C409413', 'Littelfuse P6KE6.8A DO-15'),
    'P4KE22CA': ('C3718430', 'DIOTEC P4KE22CA bidirectional 400W DO-15'),
    '2N7000': ('C9114', 'JSCJ 2N7000 TO-92'), 'L7805': ('C16807', 'ST L7805ABV TO-220 -40..125C'),
    'axial ferrite': ('C42381113', 'ZE ZER6H-6*10-2.5T 600R@100MHz 3A, 6-hole bead D6xL10 axial'),
    'power ferrite 3A axial': ('C42381113', 'ZE ZER6H-6*10-2.5T 600R@100MHz 3A, 6-hole bead D6xL10 axial'),
    'green 3mm': ('C598416', 'Kingbright L-34GD 3mm green diffused'),
    'yellow 3mm': ('C85160', 'Everlight 204-10UYD/S530-A3-L 3mm yellow diffused'),
    'red 3mm': ('C99772', 'Everlight 204-10SURD/S530-A3 3mm red diffused'),
    'MF-R010 (0,1 A)': ('C89660', 'Bourns MF-R010 PTC 0.1A 60V'), 'MF-R020 (0,2 A)': ('', 'Bourns MF-R020 PTC 0.2A 60V radial'),
    'MF-R050 (0,5 A)': ('C208476', 'Bourns MF-R050 PTC 0.5A 60V'), 'MF-R075 (0,75 A)': ('C208478', 'Bourns MF-R075 PTC 0.75A 60V'),
    'MF-R160 (1,6 A)': ('C208483', 'Bourns MF-R160 PTC 1.6A 30V'), 'MF-R185 (1,85 A)': ('', 'Bourns MF-R185 PTC 1.85A 30V radial'),
    'ATO 5A': ('C207061', 'Littelfuse 178.6165.0002 ATO fuse holder'),
    'ON/OFF': ('C131337', 'JST B2B-PH-K-S(LF)(SN)'), 'MOTOR': ('C131339', 'JST B3B-PH-K-S(LF)(SN)'),
    'MOTOR-IR': ('C131334', 'JST B4B-PH-K-S(LF)(SN)'), 'AXIS-IR': ('C131334', 'JST B4B-PH-K-S(LF)(SN)'),
    'ICSP': ('C37208', 'BOOMELE 2.54-1x6P 1x6 pin header straight'),
    'UART 5V': ('C124378', 'Ckmtw B-2100S04P-A110 1x4 pin header straight'),
    'ALT/AZ': ('C49257', 'BOOMELE 2.54-1*3P 1x3 pin header straight'),
    'P4 JP1-JP3': ('C65114', 'BOOMELE 2.54-2*3P 2x3 pin header straight (shunts only where a P4 jumper is wanted)'),
    # integrated circuits: PCBWay solders the socket and inserts the chip (the PIC blank, programmed by the owner)
    'PIC16F886-I/SP': ('C46335', 'Microchip PIC16F886-I/SP (blank)'),
    'L293D': ('C12340', 'ST L293D'),
    'LM2902N': ('C163647', 'TI LM2902KN (LM2902 pinout, -40..125C)'),
    '74HC14': ('C2907', 'TI SN74HC14N'),
    **JACKS,
}
# THT parts that need something PCBWay buys on its own BOM line (a part named only in a description gets missed):
# value -> [(accessory name, LCSC, manufacturer part and description)]. The line carries the designators of its parts.
ACCESSORY_FOOTPRINT = 'none (accessory)'
DIP14_SOCKET = ('IC socket DIP-14', 'C2874009', 'XFCN IC254V-12-14-0743 DIP-14 IC socket 7.62mm')
ACCESSORIES_THT = {
    'PIC16F886-I/SP': [('IC socket DIP-28', 'C2874014', 'XFCN IC254V-12-28-0743 DIP-28 IC socket 7.62mm')],
    'L293D': [('IC socket DIP-16', 'C2874010', 'XFCN IC254V-12-16-0743 DIP-16 IC socket 7.62mm')],
    'LM2902N': [DIP14_SOCKET],
    '74HC14': [DIP14_SOCKET],
    'ATO 5A': [('ATO blade fuse 5A', '', 'Littelfuse 0287005.PXCN ATO blade fuse 5A')],
    'ALT/AZ': [('Jumper shunt 2.54mm', 'C132448', 'Ckmtw Z-207002P0-0000 2.54mm jumper shunt (one per board, see ASSEMBLY_NOTES item 5)')],
}
NO_ACCESSORIES = {}
# THT parts whose number or parameters could not be confirmed on 2026-12-16 (listed in the order notes)
FERRITE_DOUBT = 'ZE datasheet unreadable: lead diameter and DC resistance unknown; rated -25..85 C'
STRAIGHT_PINS_DOUBT = 'the LCSC page does not say straight or right-angle: straight pins are needed'
NOT_CHECKED_THT = {
    '22p': 'not looked up on LCSC (the former C123150 is gone); the KEMET part has 5.08 mm leads (RS listing)',
    'MF-R020 (0,2 A)': 'not found on LCSC (exists in the Bourns MF-R datasheet)',
    'MF-R185 (1,85 A)': 'not found on LCSC (exists in the Bourns MF-R datasheet; MF-R200 does not exist)',
    'ATO 5A': 'the 5 A blade fuse is not on LCSC; any ATO (regular size, not mini) 5 A fuse fits',
    'axial ferrite': FERRITE_DOUBT, 'power ferrite 3A axial': FERRITE_DOUBT,
    'ICSP': STRAIGHT_PINS_DOUBT, 'UART 5V': STRAIGHT_PINS_DOUBT, 'ALT/AZ': STRAIGHT_PINS_DOUBT,
    'P4 JP1-JP3': STRAIGHT_PINS_DOUBT,
}


def with_order_fields(parts, table):
    """Copies of the parts with the order fields (LCSC, MPN from table: value -> (LCSC, MPN)); pads deliberately
    left empty are marked DNP."""
    return [part_with_order_fields(part, table) for part in parts]


def part_with_order_fields(part, table):
    ordered = copy.deepcopy(part)
    ordered['dnp'] = ordered['ref'] in DNP
    if ordered['dnp']:
        ordered['fields'] = {'LCSC': '', 'MPN': '', 'Assembly': 'DNP: ' + ascii_only(DNP[ordered['ref']])}
    elif ordered['value'] in table:
        lcsc, mpn = table[ordered['value']]
        ordered['fields'] = {'LCSC': lcsc, 'MPN': mpn, 'Assembly': 'PCBWay'}
    return ordered
