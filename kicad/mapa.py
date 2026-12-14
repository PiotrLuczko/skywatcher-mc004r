#!/usr/bin/env python3
"""Mapa uruchomieniowa płytki: punkty testowe, diody LED, zworki i złącza z położeniem (do testów i szukania usterek).

python3 mapa.py -> mc004r/smd_4layer/MAPA_TESTOWA.md. Współrzędne w mm od lewego dolnego rogu, patrząc na wierzch
(stronę układów scalonych); elementy od spodu są w tym samym układzie (widok „przez płytkę”).
"""
from pathlib import Path
import pcbnew
import netlist_smd as S

PCB = Path(__file__).parent / 'mc004r' / 'smd_4layer' / 'mc004r_smd4.kicad_pcb'
ENCODER_SIGNALS = {'RB2': 'enkoder osi A (AXIS-IR 3)', 'RB3': 'enkoder silnika B (MOTOR-IR 4)',
                   'RB4': 'enkoder silnika A (MOTOR-IR 3)', 'RB5': 'enkoder osi B (AXIS-IR 4)'}
EXPECT = {   # punkt testowy (nazwa) -> czego się spodziewać
    '12V': '12 V za wyłącznikiem i L1 (D12V)', '5V': '4,9-5,1 V', 'GND': 'masa', 'TxRxD': 'linia danych: spoczynek ok. 5 V',
    'RX': 'nóżka 18 PIC: jak TxRxD (przez 100 kΩ)', 'TX': 'nóżka 17 PIC: spoczynek 5 V, przy odpowiedzi impulsy',
    'MCLR': 'ok. 4,7 V (0 V = PIC w resecie)', 'EN': 'RC0: 5 V gdy silnik włączony', 'PWM-A': 'RC2: PWM 19,5 kHz (kierunek A)',
    'PWM-B': 'RC1: PWM 19,5 kHz (kierunek B)', 'VMOT': '12 V na L293 (za J14, F8, L2)',
    **{f'ENC-{pin}': f'{signal}: prostokąt 0/5 V przy obrocie' for pin, signal in ENCODER_SIGNALS.items()},
}
LED = {'D18': 'IN: 12 V z gniazda DC tej płytki (przed wyłącznikiem); na płytce zasilanej przez RJ45 nie świeci',
       'D10': '5V: wyjście stabilizatora', 'D11': 'COM: miga, gdy linia danych jest ściągana (rozmowa z pilotem)',
       'D12': 'RC4: sygnał z PIC-a (firmware go przełącza)', 'D21': 'MOT: 12 V silnika (za J14, F8)',
       'D22': 'OUT: 12 V do pilota i drugiej płytki (za J15)', 'D23': 'PIC: 5 V PIC-a (za J17, F4)',
       'D24': 'ENC: 5 V enkoderów i LM2902 (za J16)', 'D25': 'M>: silnik w jedną stronę', 'D26': 'M<: silnik w drugą stronę',
       **{led: f'E{i}: {pin}, {signal}' for i, (led, (pin, signal)) in
          enumerate(zip(('D27', 'D28', 'D29', 'D30'), ENCODER_SIGNALS.items()), 1)}}
JUMP = {'J9': 'ALT/AZ, listwa 3-pin z wyjmowaną zworką: piny 1-2 = oś 2 (ALT); piny 2-3 lub brak = oś 1 (AZ)', 'J13': '5 V z U1 do reszty płytki',
        'J14': '12 V do silnika', 'J15': '12 V do pilota i drugiej płytki', 'J16': '5 V enkoderów i LM2902 (74HC14 zostaje zasilony)',
        'J17': '5 V PIC-a (po przecięciu PIC nie obciąża linii danych)', 'JP1': 'P4 JP1 (RA0): rozwarta', 'JP2': 'P4 JP2 (RA1): rozwarta',
        'JP3': 'P4 JP3 (RA2): rozwarta'}
CONN = {'J2': 'DC 12 V (środek +)', 'J3': 'wyłącznik ON/OFF', 'J4': 'RJ12 pilot (HC)', 'J5': 'RJ45 druga płytka',
        'J6': 'ICSP PICkit: 1 MCLR, 2 VDD (5 V płytki), 3 GND, 4 PGD, 5 PGC, 6 wolny',
        'J7': 'UART 5 V: 1 GND, 2 TxRxD (do RX adaptera), 3 TX adaptera (przez D9), 4 DROP',
        'J10': 'MOTOR: 1 L13/OUT2 (czarny), 3 L12/OUT1 (czerwony)', 'J11': 'MOTOR-IR: 1 +5 V, 2 GND, 3 A, 4 B', 'J12': 'AXIS-IR: 1 +5 V, 2 GND, 3 A, 4 B'}


def main():
    b = pcbnew.LoadBoard(str(PCB))
    bb = b.GetBoardEdgesBoundingBox()
    val = {p['ref']: p['value'] for p in S.PARTS4}
    net = {p['ref']: next(iter(p['pins'].values()), '') for p in S.PARTS4}

    def row(ref, text):
        f = b.FindFootprintByReference(ref)
        pads = list(f.Pads())
        x = sum(p.GetPosition().x for p in pads) / len(pads); y = sum(p.GetPosition().y for p in pads) / len(pads)
        return (f'| {ref} | {"spód" if f.IsFlipped() else "wierzch"} | {pcbnew.ToMM(x - bb.GetLeft()):.1f} | '
                f'{pcbnew.ToMM(bb.GetBottom() - y):.1f} | {text} |')

    key = lambda r: (r.rstrip('0123456789'), int(''.join(c for c in r if c.isdigit()) or 0))
    out = ['# MC004-R SMD: mapa uruchomieniowa', '',
           'Plik generowany (`python3 mapa.py`). Współrzędne X, Y w mm od lewego dolnego rogu, patrząc na wierzch',
           '(strona układów scalonych, krawędź z gniazdami na dole). Rysunki: `../orders/pcbway/smd_4layer/*_assembly_*.pdf`.',
           '', '## Punkty testowe', '', '| Punkt | Strona | X | Y | Sygnał: czego się spodziewać |', '|---|---|---|---|---|']
    for r in sorted((r for r in val if r.startswith('TP')), key=key):
        out.append(row(r, f'**{val[r]}** (sieć `{net[r]}`): {EXPECT.get(val[r], "")}'))
    for title, table in (('Diody LED', LED), ('Zworki (J9 wyjmowana; pozostałe lutowane: zwarte fabrycznie oprócz JP1-JP3, przeciąć = rozłączyć)', JUMP),
                         ('Złącza', CONN)):
        out += ['', f'## {title}', '', '| Element | Strona | X | Y | Opis |', '|---|---|---|---|---|']
        out += [row(r, t) for r, t in sorted(table.items(), key=lambda kv: key(kv[0]))]
    out += ['', '## Kolejność uruchamiania nowej płytki', '',
            '1. Bez kabli: omomierz 12 V–GND i 5 V–GND (brak zwarcia).',
            '2. Zasilacz 12 V z ograniczeniem ok. 0,3 A do gniazda DC, zwarty J3 (wyłącznik): LED IN, 5V, PIC, ENC, MOT, OUT świecą;',
            '   TP 5V = 4,9-5,1 V; pobór bez silnika i pilota ok. 20-50 mA.',
            '3. Programowanie PIC przez J6 przy zasilaniu 12 V (bez `-w`): `pkcmd -p16F886 -f"MC004d.hex" -mpec`.',
            '4. Adapter USB-UART 5 V na J7 (9600 8N1): `:e1` + Enter (płytka AZ, zworka J9 zdjęta) albo `:e2` (ALT) -> odpowiedź `=...`;',
            '   LED COM miga przy nadawaniu w obie strony.',
            '5. Enkodery: obrót osi ręką -> migają E1 i E4 (oś); obrót silnika -> migają E2 i E3. Silnik: po komendzie ruchu świeci M> albo M<.',
            '6. Gdy coś nie działa: przetnij zworkę sekcji (J14 silnik, J15 wyjście 12 V, J16 enkodery, J17 PIC) i sprawdź resztę;',
            '   zworkę odtwarza kropla cyny.', '']
    PCB.with_name('MAPA_TESTOWA.md').write_text('\n'.join(out))
    print('zapisano', PCB.with_name('MAPA_TESTOWA.md'))


if __name__ == '__main__':
    main()
