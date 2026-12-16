import { test } from 'node:test';
import assert from 'node:assert/strict';
import { ElectricalSystem } from '../src/electrical.js';
import {
  EncoderGain, telescopeBoards, withCutBridges, withEncoderGain, withLinks,
} from '../src/netlist.js';
import { BOARD_DESIGNS, circuitFiles } from './helpers/project.js';

/** The telescope powered up, with the processors holding all pins as inputs. */
function poweredSystem(parts) {
  const system = new ElectricalSystem(telescopeBoards(parts));
  system.setSupply({ volts: 12, isSwitchOn: true });
  return system;
}

function assertBetween(value, low, high, name) {
  assert.ok(value >= low && value <= high, `${name} = ${value.toFixed(3)}, should be ${low}…${high}`);
}

const illuminatedSensorAmperes = 0.001;
const LAPTOP_ADAPTER_VOLTS = 19;
/** A TTL input's guaranteed low; the original, diode D3 straight from the TX pin, gave about 0.7 V. */
const ORIGINAL_LOW_LEVEL_LIMIT_VOLTS = 0.8;
const encoderPaths = [['motorA', 'RB4'], ['motorB', 'RB3'], ['axisA', 'RB2'], ['axisB', 'RB5']];

for (const design of BOARD_DESIGNS) {
  const { parts } = circuitFiles[design];

  for (const board of ['ALT', 'AZ']) {
    test(`${design}: after power-on board ${board} has 12 V and 5 V`, () => {
      const system = poweredSystem(parts);
      assertBetween(system.voltage(`${board}:D12V`), 11.2, 12, '12 V');
      assertBetween(system.voltage(`${board}:VCC`), 4.9, 5.05, '5 V');
      assertBetween(system.voltage(`${board}:VCC_U5`), 4.85, 5.05, 'PIC supply');
    });

    test(`${design}: the axis jumper on board ${board} sets RA3`, () => {
      const level = poweredSystem(parts).voltage(`${board}:RA3_PIN`);
      if (board === 'ALT') assertBetween(level, 0, 0.2, 'RA3');
      else assertBetween(level, 4.5, 5.05, 'RA3');
    });
  }

  test(`${design}: a 19 V supply (a laptop adapter) does not make the overvoltage TVS D4 conduct`, () => {
    const system = new ElectricalSystem(telescopeBoards(parts));
    system.setSupply({ volts: LAPTOP_ADAPTER_VOLTS, isSwitchOn: true });
    assertBetween(Math.abs(system.amperes('ALT', 'D4')), 0, 0.001, 'D4 current');
  });

  test(`${design}: transmitting through D3 pulls the line as low as the original did`, () => {
    const throughDiode = withLinks(withCutBridges(parts, 'JP5', [['1', '2']]), 'JP5', [['2', '3']]);
    const system = poweredSystem(throughDiode);
    system.inputs.ALT.pins.RC6.set(0);
    assertBetween(system.voltage('ALT:TXRX_BUS'), 0, ORIGINAL_LOW_LEVEL_LIMIT_VOLTS, 'line while sending a zero');
  });

  test(`${design}: the power switch cuts off both boards`, () => {
    const system = new ElectricalSystem(telescopeBoards(parts));
    system.setSupply({ volts: 12, isSwitchOn: false });
    assertBetween(system.voltage('ALT:VCC'), -0.01, 0.05, '5 V');
    assertBetween(system.voltage('AZ:VCC'), -0.01, 0.05, '5 V');
  });

  test(`${design}: the hand controller line is high at rest, and the controller pulls it to zero on both boards`, () => {
    const system = poweredSystem(parts);
    assertBetween(system.voltage('ALT:TXRX_BUS'), 4.5, 5.05, 'line at rest');
    system.inputs.handController.data.set(0);
    for (const board of ['ALT', 'AZ']) assertBetween(system.voltage(`${board}:RX_PIC`), 0, 0.4, `RX ${board}`);
  });

  test(`${design}: a low level on the processor TX pulls the line down, and a high level releases it`, () => {
    const system = poweredSystem(parts);
    const transmit = system.inputs.ALT.pins.RC6;
    transmit.set(0);
    assertBetween(system.voltage('AZ:RX_PIC'), 0, 0.4, 'AZ RX while sending a zero');
    transmit.set(1);
    assertBetween(system.voltage('AZ:RX_PIC'), 4.5, 5.05, 'AZ RX while sending a one');
  });

  for (const [sensor, pin] of encoderPaths) {
    test(`${design}: light on sensor ${sensor} reaches pin ${pin} (gain 11)`, () => {
      const system = poweredSystem(parts);
      const pinVolts = () => system.voltage(`ALT:${pin}_PIN`);
      const dark = pinVolts();
      system.inputs.ALT.lights[sensor].set(illuminatedSensorAmperes);
      assertBetween(dark, 4.5, 5.05, `${pin} in the dark`);
      assertBetween(pinVolts(), 0, 0.4, `${pin} in the light`);
    });
  }

  test(`${design}: with gain 1 (the design before 2026-12-13) the board does not see the same light`, () => {
    const system = poweredSystem(withEncoderGain(parts, EncoderGain.ONE));
    system.inputs.ALT.lights.motorA.set(illuminatedSensorAmperes);
    assertBetween(system.voltage('ALT:RB4_PIN'), 4.5, 5.05, 'RB4 in the light');
  });

  test(`${design}: the bridge drives the motor in both directions`, () => {
    const system = poweredSystem(parts);
    const { pins } = system.inputs.ALT;
    pins.RC0.set(1);
    pins.RC1.set(1);
    pins.RC2.set(0);
    assertBetween(system.motorVolts('ALT'), 9, 11.5, 'motor voltage, RC1');
    pins.RC1.set(0);
    pins.RC2.set(1);
    assertBetween(system.motorVolts('ALT'), -11.5, -9, 'motor voltage, RC2');
  });

  test(`${design}: the islands give the same voltages as the full circuit`, () => {
    const system = poweredSystem(parts);
    const watched = ['RX_PIC', 'DROP_PIC', 'RB2_PIN', 'RB3_PIN', 'RB4_PIN', 'RB5_PIN', 'MOT_A', 'MOT_B', 'TX_INV'].flatMap((net) => [`ALT:${net}`, `AZ:${net}`]);
    const states = [{ data: 0, rc6: 1, rc1: 1, light: 0 }, { data: -1, rc6: 0, rc1: 0, light: 0.001 }, { data: -1, rc6: 1, rc1: 1, light: 0.001 }];
    for (const { data, rc6, rc1, light } of states) {
      system.inputs.handController.data.set(data);
      for (const board of ['ALT', 'AZ']) {
        const { pins, lights } = system.inputs[board];
        for (const [pin, level] of [['RC6', rc6], ['RC0', 1], ['RC1', rc1], ['RC2', 0]]) pins[pin].set(level);
        for (const lamp of Object.values(lights)) lamp.set(light);
      }
      system.refreshSupply();
      const full = system.solveEverything();
      for (const net of watched) assert.ok(Math.abs(full.voltage(net) - system.voltage(net)) < 0.05, `${net}: ${full.voltage(net)} and ${system.voltage(net)}`);
    }
  });
}
