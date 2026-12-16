"""The boards built from the one definition in netlist.py: where each one's files go and which parts list it uses.

The scripts of the build (build.py, gen_sch.py, verify.py, bringup_map.py, orders.py, check_bom.py and
../simulation/export_circuit.py) take the key of a variant on the command line instead of fixed paths.
"""
import importlib
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
BOARDS_DIRECTORY = HERE / 'mc004r'
ORDERS_DIRECTORY = BOARDS_DIRECTORY / 'orders' / 'pcbway'
BUILD_MODES = ('route', 'check')
ALL = 'all'


@dataclass(frozen=True)
class Variant:
    key: str
    title: str
    project: str
    folder: str
    board_script: str
    parts_source: str           # 'module:ATTRIBUTE' holding the parts list
    part_numbers_source: str    # 'module:ATTRIBUTE' holding value -> (LCSC, manufacturer part) for the order
    accessories_source: str     # 'module:ATTRIBUTE' holding value -> what else PCBWay buys for such a part

    @property
    def directory(self) -> Path:
        return BOARDS_DIRECTORY / self.folder

    @property
    def pcb(self) -> Path:
        return self.directory / f'{self.project}.kicad_pcb'

    @property
    def order_directory(self) -> Path:
        return ORDERS_DIRECTORY / self.folder

    def parts(self) -> list[dict]:
        return imported(self.parts_source)

    def part_numbers(self) -> dict[str, tuple[str, str]]:
        return imported(self.part_numbers_source)

    def accessories(self) -> dict[str, list[tuple[str, str, str]]]:
        return imported(self.accessories_source)


def imported(source: str):
    """The object a 'module:ATTRIBUTE' source names (imported on demand: pcbnew-free scripts stay light)."""
    module, _, attribute = source.partition(':')
    return getattr(importlib.import_module(module), attribute)


VARIANTS = {
    'smd4': Variant(key='smd4', title='MC004-R SMD 4-layer', project='mc004r_smd4', folder='smd_4layer',
                    board_script='board_smd.py', parts_source='netlist_smd:PARTS4',
                    part_numbers_source='part_numbers:LCSC', accessories_source='part_numbers:ACCESSORIES_SMD'),
    'tht': Variant(key='tht', title='MC004-R THT 2-layer', project='mc004r_tht', folder='tht_2layer',
                   board_script='board_tht.py', parts_source='netlist_tht:PARTS_THT',
                   part_numbers_source='part_numbers:LCSC_THT', accessories_source='part_numbers:ACCESSORIES_THT'),
}
DEFAULT_KEY = 'smd4'


def variant(key: str) -> Variant:
    if key not in VARIANTS:
        raise SystemExit(f'unknown board {key!r}: expected one of {", ".join(VARIANTS)}')
    return VARIANTS[key]


def parse_build_args(argv: list[str]) -> tuple[list[Variant], str]:
    """build.py arguments: board keys or 'all' (default: the SMD board) and an optional 'route' or 'check'."""
    modes = [word for word in argv if word in BUILD_MODES]
    boards = [word for word in argv if word not in BUILD_MODES]
    if len(modes) > 1:
        raise SystemExit(f'choose one of {" / ".join(BUILD_MODES)}, not {" and ".join(modes)}')
    return named_variants(boards or [DEFAULT_KEY]), (modes[0] if modes else '')


def selected_variants(argv: list[str]) -> list[Variant]:
    """Boards named on the command line ('all' or keys); every board when none is named."""
    return named_variants(argv or [ALL])


def named_variants(words: list[str]) -> list[Variant]:
    keys = [key for word in words for key in (VARIANTS if word == ALL else [word])]
    return [variant(key) for key in dict.fromkeys(keys)]
