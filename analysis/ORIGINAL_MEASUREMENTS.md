# Measurements of the original MC004 board (caliper + photos, 2026-12-12)

Polska wersja: [ORIGINAL_MEASUREMENTS.pl.md](ORIGINAL_MEASUREMENTS.pl.md)

This replaces the ruler measurement of 2026-11-19. That one took the jack positions from their **top** edges, about
17 mm above the board, so perspective pushed them outwards (RJ12 by about 2 mm), and the outline came out about 1 mm
too small.

## Caliper (`photos/dimensions/`)

| Photo | What | Value |
|---|---|---|
| IMG_9718 | board width | 63.81 mm |
| IMG_9719 | board height | 53.34 mm |
| IMG_9717 | board edge (Axis_IR side) → side of RJ12 | 9.64 mm |
| IMG_9712 | RJ12 width | 13.78 mm |
| IMG_9713 | RJ45 + RJ12 together | 28.66 mm (about 29.5 from the photos and jack drawings) |
| IMG_9714 | DC jack width | 8.94 mm |
| IMG_9715 | DC jack opening (reading of the photo is ambiguous) | 6.14 mm |
| IMG_9716 | height of the RJ jacks above the laminate | 17.00 mm |

## Part positions

Photos IMG_1088, IMG_1094 (solder side, not in this repository) and `photos/Photos-1-001/IMG_9617` (empty RJ12 pads)
straightened to the outline
63.81 × 53.34 mm. Pads and holes are measured in the plane of the board, so the jack height does not distort the
result. Scale check: SOIC 1.28 mm (should be 1.27), JST-PH 2.01 (2.00), RJ 2.54–2.57 (2.54). Accuracy about ±0.3 mm.

Viewed from the IC side, jacks on the bottom edge:

| What | Value |
|---|---|
| Mounting holes | 4 × 3.2 mm, spacing **55.9 × 45.6 mm** (to be confirmed with a caliper) |
| DC jack (centre line) | 15.0 mm from the left edge, 4.2 mm from the bottom |
| RJ45 (centre) | 31.95 mm from the left edge |
| RJ12 (centre) | 47.0 mm from the left (47.3 from the caliper; 47.15 used) |
| RJ jack pegs | 6.5 mm from the bottom edge; bodies flush with the edge |
| MOTOR (centre) | top edge, 17.2 mm from the left |
| PWR_SW (centre) | left edge, 37.5 mm from the top |
| Motor_IR (centre) | right edge, 13.4 mm from the top |
| Axis_IR (centre) | right edge, 28.45 mm from the top |

**Missing:** the height of the DC jack above the laminate.

## Cable connectors

- **JST-PH, 2.0 mm pitch** (not XH 2.5 mm!), right-angle version (S…B-PH), on the jack side (bottom).
- Motor_IR and Axis_IR: 4 pins. MOTOR: **3 pins** (pin 1 = square pad). PWR_SW: 2 pins.

## The second board (AZ axis, IMG_9617/9618)

The same MC004 PCB: only the RJ45 jack (J1) is fitted; the HC and DC jacks and the PWR_SW connector are not.
