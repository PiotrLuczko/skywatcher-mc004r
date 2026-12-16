# Telescope simulation with MC004-R boards

The real `MC004d.hex` firmware runs on an emulated PIC16F886 in two boards at once. The circuit is read from the KiCad
board file of each design (`circuit/smd4.json`: the SMD board, `circuit/tht.json`: the through-hole board; the tests run
on both), and the hand controller sends commands bit by bit on the shared data line. Motors and encoders are a
mechanical model.

- `npm test` runs the tests (Node 24). The firmware is not in this repository: the main [README](../README.md) says
  where the tests expect it. Without it the tests that run it are skipped, as on GitHub Actions.
- `npm run circuit` reads the circuits of both boards again. Run it after every change to a board; a test checks that
  they match.

## Assumptions (nothing on this list has been measured)

- Current of a lit encoder sensor: 1 mA.
- Motor: 12 Ω, 3 mH, friction 0.15 A, time constant 20 ms. Its polarity and the encoder phase order are what the
  firmware requires with the JP jumpers open.
- Hand controller: draws 100 mA at 12 V, has no pull-up of its own on the data line, high-level threshold 2.5 V.
- PIC inputs switch at the guaranteed thresholds (DS40001291H, p. 245), i.e. in the worst case.
- The TX pin is released while the transmitter is off. Holding it high gives the same replies.
- Fuses have only their cold resistance; tripping is not modelled. The polymer fuses of the through-hole board have
  the largest resistance the Bourns MF-R datasheet allows for a new part (Rmax at 23 °C).
- Through-hole ferrite beads (ZE ZER6H): 0.03 Ω each; their datasheet gives no DC resistance.
- The 5 A blade fuse (ATO) of the through-hole board: 0.01 Ω, like the 5 A SMD fuse.

## Results from 2026-12-16: the fallbacks, on both boards

The tests in `test/telescope.test.js` with the original firmware; the SMD and the THT board give the same results.

| Trial | Result |
|---|---|
| JP5 switched to D3 (bridge 1-2 cut, 2-3 soldered) | both axes answer the hand controller |
| JP6 soldered (RX straight from the line) | both axes answer the hand controller |
| JP4: axis encoder lines RB2 and RB5 swapped | the reported position counts backwards |
| JP4: motor encoder lines RB3 and RB4 swapped | the reported position does not change: the firmware counts it from the axis encoder |

## Results from 2026-12-13

Gain ×1 is the design before the 2026-12-13 fix, ×11 is the original and the design after the fix. Unless stated
otherwise, results are for ×11.

| Trial | Result |
|---|---|
| Lowest sensor current, 74HC14 thresholds typical / worst case | ×1: 2.8 mA / does not work up to 8 mA; ×11: 0.25 / 0.32 mA |
| Motion at 1°/s for 2 s at 1 mA | ×1: the hand controller sees 0°, the axis moved 10°; ×11: 1.94° and 1.94° |
| Supply 8–15 V | 5.0 V on both boards, both axes answer |
| Reversed supply | no current flows, the boards do not start |
| Supply 24 V | 3.6 A flows through D4 |
| Goto by 12.8° on both axes at once | both arrive and stop by themselves |
| Turning the telescope by hand by 12° and −20° | position agrees to 0.05° |
| 12 V on the data line or DROP | 0.06 mA into the PIC pin; with the data line shorted there is no communication |
| One board without 12 V | the data line sits at 2.35 V, both axes go silent |
| One board without jumper J17 | only its axis goes silent |
| Stalled motor | 0.67 A, full duty cycle, the firmware reports no error |
| 5 V shorted to ground | the regulator limits the current to 0.7 A, the hand controller does not work |
| Extra data line capacitance up to 5 nF | 49 µs edge with a 104 µs bit |

The fault trials were run with throwaway scripts; they are not in the test suite yet. A web page for the emulator is
also still missing.
