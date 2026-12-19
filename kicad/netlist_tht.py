"""THT parts: PARTS_THT = the produced through-hole board (mc004r/tht_2layer/): netlist.py with the order fields."""
import netlist
import part_numbers

# the original's four holes sit in the middle of the 150 x 166 mm board: without screws in the corners it would flex
CORNER_HOLES = [netlist.mounting_hole(f'H{i}') for i in range(5, 9)]
PARTS_THT = part_numbers.with_order_fields(netlist.PARTS + CORNER_HOLES, part_numbers.LCSC_THT)
PWR_FLAGS = netlist.PWR_FLAGS
