"""THT parts: PARTS_THT = the produced through-hole board (mc004r/tht_2layer/): netlist.py with the order fields."""
import netlist
import part_numbers

PARTS_THT = part_numbers.with_order_fields(netlist.PARTS, part_numbers.LCSC_THT)
PWR_FLAGS = netlist.PWR_FLAGS
