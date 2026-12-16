#!/usr/bin/env python3
"""Generates the KiCad schematic of a board from its parts list: python3 gen_sch.py [smd4|tht] (see variants.py)

Every pin gets a net label (local label) exactly at its connection point; pins without a net
get a no-connect marker. Symbols are taken from the KiCad libraries installed on the system
and embedded in the file (with `extends` inheritance expanded).
"""
import re, uuid, json
from pathlib import Path
from sexpr import parse, dump, Str, find, first

import orig
from kicadlibs import SYMDIR as LIBDIR
OUT = Path(__file__).parent / 'mc004r' / 'smd_4layer'
PROJECT = 'mc004r_smd4'
ROOT_UUID = str(uuid.uuid5(uuid.NAMESPACE_URL, PROJECT + '-root'))
GRID = 2.54


def uid(*k):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, PROJECT + '/' + '/'.join(map(str, k))))


def snap(v):
    return round(round(v / GRID) * GRID, 4)


_libcache = {}
def lib_symbols(lib):
    if lib not in _libcache:
        local = Path(__file__).parent / 'lib' / f'{lib}.kicad_sym'     # the project's own library
        tree = parse((local if local.exists() else LIBDIR / f'{lib}.kicad_sym').read_text())[0]
        _libcache[lib] = {s[1]: s for s in find(tree, 'symbol')}
    return _libcache[lib]


def flat_symbol(lib, name):
    """A library symbol with `extends` expanded, name 'Lib:Name'."""
    syms = lib_symbols(lib)
    s = syms[name]
    ext = first(s, 'extends')
    if not ext:
        out = [x for x in s]
        out[1] = Str(f'{lib}:{name}')
        return out
    parent = flat_symbol(lib, ext[1])
    pname = parent[1].split(':', 1)[1]
    out = ['symbol', Str(f'{lib}:{name}')]
    child_props = {p[1]: p for p in find(s, 'property')}
    parent_props = {e[1] for e in parent[2:] if isinstance(e, list) and e[0] == 'property'}
    extra = [p for name, p in child_props.items() if name not in parent_props]   # properties only in the derived symbol
    for e in parent[2:]:
        if isinstance(e, list) and e[0] == 'property' and e[1] in child_props:
            out.append(child_props[e[1]])
        elif isinstance(e, list) and e[0] == 'symbol':
            out.extend(extra); extra = []
            sub = list(e)
            sub[1] = Str(sub[1].replace(pname, name, 1))
            out.append(sub)
        else:
            out.append(e)
    return out


def pins_by_unit(sym):
    """{unit: [(number, x, y, angle)]}; unit 0 = shared by all units. Style 1 only."""
    name = sym[1].split(':', 1)[1]
    res = {}
    for sub in find(sym, 'symbol'):
        m = re.match(re.escape(name) + r'_(\d+)_(\d+)$', sub[1])
        if not m or m.group(2) not in ('0', '1'):
            continue
        u = int(m.group(1))
        for p in find(sub, 'pin'):
            at = first(p, 'at'); num = first(p, 'number')[1]
            res.setdefault(u, []).append((str(num), float(at[1]), float(at[2]), int(float(at[3]))))
    return res


def font(size=1.27):
    return ['effects', ['font', ['size', size, size]]]


def prop(name, value, x, y, hide=False, angle=0):
    e = font()
    if hide:
        e.append(['hide', 'yes'])
    return ['property', Str(name), Str(value), ['at', x, y, angle], e]


def glabel(net, x, y, ang, just, uuid):
    """Global label: the net has a name without "/" in the netlist (as on the board)."""
    return ['global_label', Str(net), ['shape', 'passive'], ['at', x, y, ang], ['fields_autoplaced', 'yes'],
            ['effects', ['font', ['size', 1.27, 1.27]], ['justify', just]], ['uuid', Str(uuid)],
            ['property', Str('Intersheetrefs'), Str('${INTERSHEET_REFS}'), ['at', x, y, 0],
             ['effects', ['font', ['size', 1.27, 1.27]], ['hide', 'yes']]]]


def no_bom(part):
    return part['group'] == 'mech' or any(k in part['fp'] for k in ('TestPoint', 'MountingHole', 'SolderJumper'))


def build(parts=None, pwr_flags=None, out=None, project=None, title='MC004-R SMD 4-layer', notes=None):
    global OUT, PROJECT, ROOT_UUID
    import netlist_smd as S
    parts = parts if parts is not None else S.PARTS4
    pwr_flags = pwr_flags if pwr_flags is not None else S.PWR_FLAGS
    if out: OUT = Path(out)
    if project:
        PROJECT = project; ROOT_UUID = str(uuid.uuid5(uuid.NAMESPACE_URL, project + '-root'))
    lib_embed = {}
    items = []          # symbols, labels, no_connect
    placed = []         # for checking: (ref, unit, x, y)
    # layout: groups in columns
    groups = []
    for prt in parts:
        if prt['group'] not in groups:
            groups.append(prt['group'])
    GW, PAGE_H = 340, 760
    origin, width, cursor, rowh = {}, {}, {}, {}
    gx, gy = 25, 25
    # group height estimated from the number of symbols (rows of ~6 symbols, ~45 mm per row)
    for g in groups:
        n = sum(1 for prt in parts if prt['group'] == g) + 3
        est = (n // 6 + 1) * 48
        if gy + est > PAGE_H and gy > 25:
            gx += GW + 30; gy = 25
        origin[g] = (gx, gy); width[g] = GW; cursor[g] = [gx, gy]; rowh[g] = 0
        gy += est + 20
    pinpos = {}         # (ref, pin) -> (x, y)

    def place(g, w, h):
        cx, cy = cursor[g]
        if cx + w > origin[g][0] + width[g]:
            cx = origin[g][0]; cy += rowh[g] + 12; rowh[g] = 0
        cursor[g] = [cx + w + 6, cy]
        rowh[g] = max(rowh[g], h)
        return cx, cy

    for part in parts:
        lib, name = part['lib'].split(':')
        sym = flat_symbol(lib, name)
        lib_embed[part['lib']] = sym
        pu = pins_by_unit(sym)
        units = sorted(u for u in pu if u != 0) or [1]
        for u in units:
            pins = pu.get(u, []) + pu.get(0, [])
            if pins:
                xs = [p[1] for p in pins]; ys = [-p[2] for p in pins]
                minx, maxx, miny, maxy = min(xs), max(xs), min(ys), max(ys)
            else:
                minx = maxx = miny = maxy = 0
            lab = 22 if part['group'] != 'mech' else 0      # room for labels
            w = (maxx - minx) + 2 * lab + 4
            h = (maxy - miny) + 14
            ox, oy = place(part['group'], w, h)
            sx, sy = snap(ox + lab - minx), snap(oy + 6 - miny)
            placed.append((part['ref'], u, sx, sy))
            sym_inst = ['symbol', ['lib_id', Str(part['lib'])], ['at', sx, sy, 0], ['unit', u],
                        ['exclude_from_sim', 'no'], ['in_bom', 'no' if no_bom(part) else 'yes'], ['on_board', 'yes'],
                        ['dnp', 'yes' if part.get('dnp') else 'no'], ['fields_autoplaced', 'yes'], ['uuid', Str(uid(part['ref'], u))],
                        prop('Reference', part['ref'], sx, snap(sy + miny - 3)),
                        prop('Value', part['value'], sx, snap(sy + maxy + 3)),
                        prop('Footprint', part['fp'], sx, sy, hide=True),
                        prop('Datasheet', '', sx, sy, hide=True),
                        prop('Description', part['note'], sx, sy, hide=True)]
            for fname, fval in part.get('fields', {}).items():   # e.g. LCSC, MPN (for ordering)
                sym_inst.append(prop(fname, fval, sx, sy, hide=True))
            for (num, px, py, ang) in pins:
                sym_inst.append(['pin', Str(num), ['uuid', Str(uid(part['ref'], 'pin', num, u))]])
            sym_inst.append(['instances', ['project', Str(PROJECT),
                             ['path', Str('/' + ROOT_UUID), ['reference', Str(part['ref'])], ['unit', u]]]])
            items.append(sym_inst)
            for (num, px, py, ang) in pins:
                x, y = round(sx + px, 4), round(sy - py, 4)
                if (part['ref'], num) in pinpos:
                    continue     # shared pin (unit 0) already handled
                pinpos[(part['ref'], num)] = (x, y)
                net = part['pins'].get(num, '__MISSING__')
                if net == '__MISSING__':
                    raise SystemExit(f'{part["ref"]}: no assignment for pin {num}')
                if net is None:
                    items.append(['no_connect', ['at', x, y], ['uuid', Str(uid(part['ref'], 'nc', num))]])
                else:
                    la = (ang + 180) % 360
                    just = {0: 'left', 90: 'left', 180: 'right', 270: 'right'}[la]
                    items.append(glabel(net, x, y, la, just, uid(part['ref'], 'lbl', num)))
        # check: does netlist.py have pins the symbol does not have
        allpins = {p[0] for ps in pu.values() for p in ps}
        extra = set(part['pins']) - allpins
        if extra:
            raise SystemExit(f'{part["ref"]}: pins not in the symbol: {extra}')

    # power flags
    flag = flat_symbol('power', 'PWR_FLAG')
    lib_embed['power:PWR_FLAG'] = flag
    for i, net in enumerate(pwr_flags):
        x, y = snap(gx + GW + 60 + (i % 6) * 30), snap(40 + (i // 6) * 30)
        items.append(['symbol', ['lib_id', Str('power:PWR_FLAG')], ['at', x, y, 0], ['unit', 1],
                      ['exclude_from_sim', 'no'], ['in_bom', 'yes'], ['on_board', 'yes'], ['dnp', 'no'],
                      ['uuid', Str(uid('flag', net))],
                      prop('Reference', f'#FLG0{i+1}', x, y - 5, hide=True), prop('Value', 'PWR_FLAG', x, y - 4),
                      prop('Footprint', '', x, y, hide=True), prop('Datasheet', '', x, y, hide=True),
                      ['pin', Str('1'), ['uuid', Str(uid('flag', net, 'p'))]],
                      ['instances', ['project', Str(PROJECT), ['path', Str('/' + ROOT_UUID),
                                     ['reference', Str(f'#FLG0{i+1}')], ['unit', 1]]]]])
        items.append(glabel(net, x, y, 270, 'right', uid('flag', net, 'l')))

    notes = notes or [
        f'MC004-R: Sky-Watcher Dobsonian axis board (Flextube 300P SynScan), SMD, 4 layers, {orig.SIZE_TEXT} (the size of the original).',
        'PIC16F886 connections 1:1 with MC004 (ozarchie schematic 2025-09-29 + disassembly of MC004d.hex; encoders follow the original tracks, the schematic is wrong there).',
        'Changes: protection of the TxRxD/DROP lines and the supply, transmitting through 74HC14 + 2N7002 (Q1, Q2), ICSP, UART, LEDs, TPs.',
        'J9 ALT/AZ: jumper on pins 1-2 = axis 2 (ALT), on 2-3 or none = axis 1 (AZ). JP1-JP3 open. LCSC / MPN / Assembly fields (hidden) next to the symbols.',
        'Every pin has a net label; net names are described in kicad/netlist.py (connections) and netlist_smd.py (SMD footprints).',
    ]
    for i, t in enumerate(notes):
        items.append(['text', Str(t), ['exclude_from_sim', 'no'], ['at', 25, 800 + i * 4, 0],
                      ['effects', ['font', ['size', 2, 2]], ['justify', 'left', 'bottom']], ['uuid', Str(uid('note', i))]])

    sch = ['kicad_sch', ['version', 20250114], ['generator', Str('eeschema')], ['generator_version', Str('9.0')],
           ['uuid', Str(ROOT_UUID)], ['paper', Str('A0')],
           ['title_block', ['title', Str(title)], ['date', Str('2026-12-16')], ['rev', Str('D')],
            ['company', Str('Sky-Watcher Dobsonian – repair')]],
           ['lib_symbols'] + list(lib_embed.values())] + items + \
          [['sheet_instances', ['path', Str('/'), ['page', Str('1')]]], ['embedded_fonts', 'no']]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f'{PROJECT}.kicad_sch').write_text(dump(sch) + '\n')
    write_library_tables(OUT)
    pro = OUT / f'{PROJECT}.kicad_pro'
    if not pro.exists() or json.loads(pro.read_text()).get('meta', {}).get('version', 0) < 3:
        pro.write_text(json.dumps({'meta': {'filename': f'{PROJECT}.kicad_pro', 'version': 3}}, indent=2))
    print(f'OK: {len(parts)} parts, {sum(1 for i in items if i[0]=="label")} labels, '
          f'{sum(1 for i in items if i[0]=="no_connect")} NC')


def write_library_tables(directory):
    """The project's own symbol and footprint library (lib/), found relative to the board folder."""
    (directory / 'fp-lib-table').write_text(
        '(fp_lib_table\n  (version 7)\n  (lib (name "MC004R")(type "KiCad")(uri "${KIPRJMOD}/../../lib/MC004R.pretty")'
        '(options "")(descr "MC004-R project footprints (vertical jacks, solder jumpers)"))\n)\n')
    (directory / 'sym-lib-table').write_text(
        '(sym_lib_table\n  (version 7)\n  (lib (name "MC004R")(type "KiCad")(uri "${KIPRJMOD}/../../lib/MC004R.kicad_sym")'
        '(options "")(descr "MC004-R project symbols"))\n)\n')


if __name__ == '__main__':
    import sys
    import netlist
    from variants import DEFAULT_KEY, variant
    board = variant(sys.argv[1] if len(sys.argv) > 1 else DEFAULT_KEY)
    build(parts=board.parts(), pwr_flags=netlist.PWR_FLAGS, out=board.directory, project=board.project, title=board.title)
