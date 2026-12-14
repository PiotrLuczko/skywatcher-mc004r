/**
 * Fast circuit solving during the simulation. With the supply rail voltages fixed, the circuit splits into small,
 * independent islands (one encoder path, the hand controller bus, the motor bridge…). An island's result depends only on its inputs
 * and the state of gates with hysteresis, so it is cached.
 */
import { Circuit } from './circuit.js';

const RAIL_TOLERANCE_VOLTS = 0.01;

export class IslandSolver {
  constructor(elements, rails) {
    this.rails = rails;
    this.islandByNet = new Map();
    this.islands = connectedGroups(elements, rails).map((group) => new Island(group, rails));
    for (const island of this.islands) for (const net of island.nets) this.islandByNet.set(net, island);
  }

  get islandCount() {
    return this.islands.length;
  }

  /** Takes new rail voltages and forgets cached results, but only on a noticeable change; tells whether it did. */
  setRails(rails) {
    const hasChanged = Object.entries(rails).some(([net, volts]) => Math.abs(volts - this.rails[net]) > RAIL_TOLERANCE_VOLTS);
    if (!hasChanged) return false;
    this.rails = rails;
    for (const island of this.islands) island.setRails(rails);
    return true;
  }

  voltage(net) {
    return this.reader(net)();
  }

  /** A function reading a net's voltage, or undefined when the net depends on no input. */
  reader(net) {
    if (net in this.rails) return () => this.rails[net];
    const island = this.islandByNet.get(net);
    return island && (() => island.solution.voltage(net));
  }
}

class Island {
  constructor(elements, rails) {
    this.circuit = new Circuit(rails);
    for (const element of elements) this.circuit.add(element);
    this.nets = new Set(elements.flatMap((element) => element.nets).filter((net) => !(net in rails)));
    this.inputs = [...new Set(elements.map((element) => element.input).filter(Boolean))];
    this.gates = elements.filter((element) => element.hasMemory);
    this.remembered = new Map();
    this.currentSolution = null;
    for (const input of this.inputs) input.listeners.push(() => { this.currentSolution = null; });
  }

  setRails(rails) {
    this.circuit.setFixedVolts(rails);
    this.remembered.clear();
    this.currentSolution = null;
  }

  get solution() {
    this.currentSolution ??= this.solve();
    return this.currentSolution;
  }

  solve() {
    const key = [...this.inputs.map((input) => input.value), ...this.gates.map((gate) => gate.state)].join();
    const known = this.remembered.get(key);
    if (known) {
      this.gates.forEach((gate, index) => { gate.state = known.gateStates[index]; });
      return known.solution;
    }
    const solution = this.circuit.solve();
    this.remembered.set(key, { solution, gateStates: this.gates.map((gate) => gate.state) });
    return solution;
  }
}

/** Groups of elements connected by nets other than the rails; groups without inputs are skipped, as their voltages never change. */
function connectedGroups(elements, rails) {
  const groups = new DisjointSets();
  const ownNets = (element) => element.nets.filter((net) => !(net in rails));
  for (const element of elements) {
    const [first, ...others] = ownNets(element);
    for (const net of others) groups.join(first, net);
  }
  const elementsByRoot = new Map();
  for (const element of elements) {
    const [net] = ownNets(element);
    if (net === undefined) continue;
    const root = groups.rootOf(net);
    elementsByRoot.set(root, [...(elementsByRoot.get(root) ?? []), element]);
  }
  return [...elementsByRoot.values()].filter((group) => group.some((element) => element.input));
}

class DisjointSets {
  constructor() {
    this.parents = new Map();
  }

  rootOf(item) {
    let root = item;
    while (this.parents.has(root)) root = this.parents.get(root);
    return root;
  }

  join(a, b) {
    const [rootA, rootB] = [this.rootOf(a), this.rootOf(b)];
    if (rootA !== rootB) this.parents.set(rootA, rootB);
  }
}
