/**
 * DC analysis by the node-voltage method. Nonlinear elements are piecewise linear and have a state
 * (e.g. a diode: blocking / conducting); the system of equations is solved until no element changes its state.
 * Logic chips switch (updateLogic) only after the voltages have settled, as in reality.
 */

/** Leakage of every node to ground; thanks to it an unconnected pin has a defined voltage. */
const LEAKAGE_SIEMENS = 1e-9;
const MAX_ITERATIONS = 600;
const MAX_LOGIC_CHANGES = 100;
/** After this many steps states change one at a time, which breaks oscillations between coupled elements. */
const SIMULTANEOUS_ITERATIONS = 40;

export class Circuit {
  /** `fixedVolts`: nets with a fixed voltage (at least ground), e.g. { GND: 0 }. */
  constructor(fixedVolts) {
    this.fixedVolts = fixedVolts;
    this.nodeIndexes = new Map();
    this.elements = [];
    this.isBound = false;
  }

  add(element) {
    this.elements.push(element);
    this.isBound = false;
    return element;
  }

  setFixedVolts(fixedVolts) {
    this.fixedVolts = fixedVolts;
    if (this.isBound) this.equations.setFixedVolts(Object.values(fixedVolts));
  }

  /** Steady state: capacitors do not conduct, they only take the initial voltage for advance(). */
  solve() {
    return this.solveStep(Infinity);
  }

  /** State after `seconds` (backward Euler integration). */
  advance(seconds) {
    return this.solveStep(seconds);
  }

  solveStep(seconds) {
    if (!this.isBound) this.bind();
    this.equations.stepSeconds = seconds;
    const voltages = this.findStableVoltages();
    for (const element of this.elements) element.remember?.(voltages);
    return new Solution(this.nodeIndexes, voltages);
  }

  findStableVoltages() {
    for (let change = 0; change < MAX_LOGIC_CHANGES; change += 1) {
      const voltages = this.settleElectrically();
      if (!this.updateStates('updateLogic', voltages)) return voltages;
    }
    throw new Error('Logic chips keep switching forever (the circuit oscillates)');
  }

  settleElectrically() {
    for (let iteration = 0; iteration < MAX_ITERATIONS; iteration += 1) {
      const voltages = this.solveLinear();
      if (!this.updateStates('updateState', voltages, iteration < SIMULTANEOUS_ITERATIONS)) return voltages;
    }
    throw new Error('The circuit has no stable operating point in the assumed model');
  }

  bind() {
    const unknownNets = this.unknownNetsByDegree();
    const fixedNets = Object.keys(this.fixedVolts);
    this.nodeIndexes = new Map([...unknownNets, ...fixedNets].map((net, index) => [net, index]));
    for (const element of this.elements) element.connect((net) => this.nodeIndexes.get(net));
    this.equations = new Equations(unknownNets.length, Object.values(this.fixedVolts));
    this.isBound = true;
  }

  /** Nodes with the fewest connections go first: elimination then creates the fewest new terms. */
  unknownNetsByDegree() {
    const degrees = new Map();
    for (const net of this.elements.flatMap((element) => element.nets)) degrees.set(net, (degrees.get(net) ?? 0) + 1);
    return [...degrees.keys()].filter((net) => !(net in this.fixedVolts)).sort((a, b) => degrees.get(a) - degrees.get(b));
  }

  solveLinear() {
    this.equations.clear();
    for (const element of this.elements) element.stamp(this.equations);
    return this.equations.solve();
  }

  updateStates(method, voltages, isSimultaneous = true) {
    let hasChanged = false;
    for (const element of this.elements) {
      if (!element[method]?.(voltages)) continue;
      hasChanged = true;
      if (!isSimultaneous) return true;
    }
    return hasChanged;
  }
}

export class Solution {
  constructor(nodeIndexes, voltages) {
    this.nodeIndexes = nodeIndexes;
    this.voltages = voltages;
  }

  voltage(net) {
    const index = this.nodeIndexes.get(net);
    if (index === undefined) throw new Error(`No net "${net}" in the circuit`);
    return this.voltages[index];
  }
}

/**
 * Current balance equations at the nodes, solved by Gaussian elimination. Unknown nodes come first, then nodes
 * with a fixed voltage: their rows are skipped and their columns moved to the right-hand side.
 */
class Equations {
  constructor(size, fixedVolts) {
    this.size = size;
    this.stride = size + fixedVolts.length;
    this.matrix = new Float64Array(this.stride * this.stride);
    this.injected = new Float64Array(this.stride);
    this.setFixedVolts(fixedVolts);
  }

  setFixedVolts(fixedVolts) {
    this.fixedVolts = fixedVolts;
  }

  clear() {
    this.matrix.fill(0);
    this.injected.fill(0);
    for (let node = 0; node < this.size; node += 1) this.matrix[node * this.stride + node] = LEAKAGE_SIEMENS;
  }

  /** Current from node `from` to `to` equal to siemens · (V(plus) − V(minus)). */
  controlledCurrent(from, to, plus, minus, siemens) {
    const { matrix, stride } = this;
    matrix[from * stride + plus] += siemens;
    matrix[from * stride + minus] -= siemens;
    matrix[to * stride + plus] -= siemens;
    matrix[to * stride + minus] += siemens;
  }

  conductance(a, b, siemens) {
    this.controlledCurrent(a, b, a, b, siemens);
  }

  constantCurrent(from, to, amperes) {
    this.injected[from] -= amperes;
    this.injected[to] += amperes;
  }

  /** A branch with an electromotive force: current from → to = (V(from) − V(to) − volts) / ohms. */
  branch(from, to, volts, ohms) {
    this.conductance(from, to, 1 / ohms);
    this.constantCurrent(from, to, -volts / ohms);
  }

  solve() {
    this.moveFixedVoltsToRightSide();
    const { matrix, injected, size, stride } = this;
    for (let column = 0; column < size; column += 1) {
      this.bringPivotToDiagonal(column);
      const pivot = matrix[column * stride + column];
      for (let row = column + 1; row < size; row += 1) {
        const factor = matrix[row * stride + column] / pivot;
        if (factor === 0) continue;
        for (let k = column + 1; k < size; k += 1) matrix[row * stride + k] -= factor * matrix[column * stride + k];
        injected[row] -= factor * injected[column];
      }
    }
    return this.substituteBack();
  }

  moveFixedVoltsToRightSide() {
    const { matrix, injected, size, stride, fixedVolts } = this;
    for (let row = 0; row < size; row += 1) {
      for (let index = 0; index < fixedVolts.length; index += 1) injected[row] -= matrix[row * stride + size + index] * fixedVolts[index];
    }
  }

  bringPivotToDiagonal(column) {
    const { matrix, injected, size, stride } = this;
    let best = column;
    for (let row = column + 1; row < size; row += 1) {
      if (Math.abs(matrix[row * stride + column]) > Math.abs(matrix[best * stride + column])) best = row;
    }
    if (best === column) return;
    for (let k = column; k < size; k += 1) {
      [matrix[column * stride + k], matrix[best * stride + k]] = [matrix[best * stride + k], matrix[column * stride + k]];
    }
    [injected[column], injected[best]] = [injected[best], injected[column]];
  }

  substituteBack() {
    const { matrix, injected, size, stride, fixedVolts } = this;
    const voltages = new Float64Array(stride);
    voltages.set(fixedVolts, size);
    for (let row = size - 1; row >= 0; row -= 1) {
      let sum = injected[row];
      for (let k = row + 1; k < size; k += 1) sum -= matrix[row * stride + k] * voltages[k];
      voltages[row] = sum / matrix[row * stride + row];
    }
    return voltages;
  }
}
