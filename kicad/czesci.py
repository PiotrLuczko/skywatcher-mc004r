"""Tabela części wariantu SMD (4 warstwy): wartość z netlist_smd.py -> numer LCSC i część producenta.

Używana przez export_montaz.py (BOM dla PCBWay; LCSC jako preferowany dostawca), netlist_smd.py (ukryte pola
LCSC / MPN w schemacie) i check_bom.py. Numery sprawdzone na lcsc.com 2026-11-19/20 oraz 2026-11-26
(SMAJ18CA, PTC 2,0 A i 1,5 A, bezpiecznik 5 A, ferryt mocy); stany magazynowe się zmieniają.
(Dawniej export_jlcpcb.py; paczki JLCPCB wycofane 2026-11-26.)
"""
import re

# wartość -> (LCSC, opis producenta); sprawdzone na stronach produktów / wynikach wyszukiwania LCSC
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
    'zielona 0805': ('C2297', 'KENTO KT-0805G'), 'żółta 0805': ('C2296', 'KENTO KT-0805Y'),
    'czerwona 0805': ('C84256', 'NATIONSTAR NCD0805R1'),
    'ferryt 600R 0805': ('C21286', 'FH CBW201209U601T 600R@100MHz 1.5A'),
    'ferryt mocy 120R 0805': ('C79382', 'muRata BLM21PG121SN1D 120R@100MHz 3A 30mR'),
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
    'zielona 3mm': 'LED green 3mm', 'żółta 3mm': 'LED yellow 3mm', 'czerwona 3mm': 'LED red 3mm',
    'zielona 0805': 'LED green 0805', 'żółta 0805': 'LED yellow 0805', 'czerwona 0805': 'LED red 0805',
    'ferryt osiowy': 'Ferrite bead axial 600R', 'ferryt 600R 0805': 'Ferrite bead 600R 0805',
    'PTC 1206 0,1 A': 'PTC resettable fuse 0.1A 1206', 'PTC 1206 0,2 A': 'PTC resettable fuse 0.2A 1206',
    'PTC 1206 0,5 A': 'PTC resettable fuse 0.5A 1206', 'PTC 1812 2,0 A': 'PTC resettable fuse 2.0A 1812',
    'PTC 1812 1,5 A': 'PTC resettable fuse 1.5A 1812', 'ferryt mocy 120R 0805': 'Power ferrite bead 120R 3A 0805',
    'PTC 1812 0,75 A': 'PTC resettable fuse 0.75A 1812',
    'MF-R010 (0,1 A)': 'PTC resettable fuse 0.1A radial', 'MF-R020 (0,2 A)': 'PTC resettable fuse 0.2A radial',
    'MF-R050 (0,5 A)': 'PTC resettable fuse 0.5A radial', 'MF-R075 (0,75 A)': 'PTC resettable fuse 0.75A radial',
    'MF-R160 (1,6 A)': 'PTC resettable fuse 1.6A radial', 'MF-R200 (2,0 A)': 'PTC resettable fuse 2.0A radial',
    'SF-1206F500 (5 A)': 'Fuse 5A fast 1206', 'ATO 5A': 'ATO blade fuse holder + 5A fuse',
    'L78M05ABDT (-40 C)': '5V regulator L78M05ABDT', 'L7805': '5V regulator L7805ABV',
    'ZW 5V': 'Jumper header 1x2 (5V)', 'ZW 12V WYJ': 'Jumper header 1x2 (12V OUT)',
    'ZW SILNIK': 'Jumper header 1x2 (MOTOR)', 'ZW 5V PIC': 'Jumper header 1x2 (5V PIC)',
    'ZW 5V ENK': 'Jumper header 1x2 (5V ENCODER)', 'ALT/AZ': 'Pin header 1x3 (ALT/AZ)',
    'P4 JP1-JP3': 'Pin header 2x3 (P4)', 'UART 5V': 'Pin header 1x4 (UART)', 'ICSP': 'Pin header 1x6 (ICSP)',
    'ON/OFF': 'JST PH 2-pin (ON/OFF switch)', 'MOTOR': 'JST PH 3-pin (MOTOR)',
    'MOTOR-IR': 'JST PH 4-pin (encoder)', 'AXIS-IR': 'JST PH 4-pin (encoder)',
    'HC': 'RJ12 6P6C jack (hand controller)', 'AZ MOTOR': 'RJ45 8P8C jack', 'DC 12V 5.5/2.1': 'DC jack 5.5x2.0mm vertical (for 5.5x2.1mm plug)',
    '10u/50V X7R': '10uF 50V X7R', '10u/50V 1206': '10uF 50V', '10u/50V': '10uF 50V', '47u/50V': '47uF 50V',
    '100u/50V': '100uF 50V', '100n': '100nF', '100n/50V': '100nF', '1n': '1nF', '22p': '22pF', '100p': '100pF',
    '20MHz': 'Crystal 20MHz',
    # półprzewodniki: typ + nazwa
    'S1M': 'Rectifier diode S1M 1A 1000V', '1N4007': 'Rectifier diode 1N4007 1A 1000V',
    'SS34': 'Schottky diode SS34 3A 40V', '1N5822': 'Schottky diode 1N5822 3A 40V',
    'BAT54': 'Schottky diode BAT54', 'BAT85': 'Schottky diode BAT85',
    '1N4148W': 'Switching diode 1N4148W', '1N4148': 'Switching diode 1N4148',
    'SMAJ18CA': 'TVS diode SMAJ18CA bidirectional', 'P4KE22CA': 'TVS diode P4KE22CA bidirectional',
    'SMAJ6.0A': 'TVS diode SMAJ6.0A unidirectional', 'P6KE6.8A': 'TVS diode P6KE6.8A unidirectional',
    'SMBJ18A': 'TVS diode SMBJ18A unidirectional', 'P6KE18A': 'TVS diode P6KE18A unidirectional',
    '2N7002': 'N-MOSFET 2N7002', '2N7000': 'N-MOSFET 2N7000',
    'LM2902D': 'Quad op-amp LM2902', 'LM2902N': 'Quad op-amp LM2902',
    '74HC14D': 'Hex Schmitt inverter 74HC14', '74HC14': 'Hex Schmitt inverter 74HC14',
    'L293DD': 'Motor driver L293DD', 'L293D': 'Motor driver L293D',
    'PIC16F886-I/SO': 'Microcontroller PIC16F886-I/SO', 'PIC16F886-I/SP': 'Microcontroller PIC16F886-I/SP',
}


def en(val):
    """Opis wartości dla obsługi fabryki: po angielsku, kropka dziesiętna, bez polskich znaków."""
    if val in EN:
        return EN[val]
    m = re.fullmatch(r'(\d+)([RkM])(\d*)', val)
    if m:                                         # 4k7 -> 4.7k, 220R -> 220 ohm
        a, u, d = m.groups()
        return f'Resistor {a}{"." + d if d else ""}{" ohm" if u == "R" else u}'
    return ascii_only(val)


PL = str.maketrans('ąćęłńóśźżĄĆĘŁŃÓŚŹŻ', 'acelnoszzACELNOSZZ')


def ascii_only(text):
    """Pliki dla fabryki tylko w ASCII: polskie litery w CSV bywają odczytywane jako krzaczki."""
    return text.translate(PL).encode('ascii', 'replace').decode()

# pola zostają puste, tak jak na oryginalnych płytkach (oznaczenie -> powód)
DNP = {
    'C18': 'pojemność na wyjściach L293 przy PWM 19,5 kHz tylko go grzeje',
    **{ref: 'obejście wzmacniacza LM2902, potrzebne tylko bez U7' for ref in ('R5', 'R6', 'R7', 'R11')},
    'C28': 'filtr linii TxRxD, w oryginale pusty',
    'C31': 'filtr linii DROP, w oryginale pusty',
}
# gniazda i listwa UART: bez numeru LCSC (PCBWay kupuje wg numeru producenta, np. Digi-Key / Mouser)
LCSC.update({
    'DC 12V 5.5/2.1': ('', 'SameSky(CUI) PJ-006A DC jack 5.5x2.0mm pin (mates with 5.5x2.1mm plug) VERTICAL, height 13.2mm'),
    'HC': ('', 'On-Shore PJ012-6P6CX RJ12 6P6C jack VERTICAL (top entry), unshielded, height 16.4mm'),
    'AZ MOTOR': ('', 'On-Shore PJ012-8P8CX RJ45 8P8C jack VERTICAL (top entry), unshielded, height 16.4mm'),
    'UART 5V': ('', 'Amphenol 95293-401A04LF 1x4 SMD pin header'),
    'ALT/AZ': ('', 'Amphenol 95293-401A03LF 1x3 SMD pin header (optional 2.54mm jumper shunt e.g. LCSC C132447, see ASSEMBLY_NOTES item 4)'),
})
NO_PART = ('TestPoint', 'MountingHole', 'SolderJumper')     # same pola miedzi
LCSC['ICSP'] = ('C178297', 'Amphenol 95293-401A06LF 1x6 SMD pin header')
