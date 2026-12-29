"""Local selection of Qiskit compilation candidates."""
from dataclasses import dataclass

from qiskit import QuantumCircuit, transpile
from qiskit.transpiler import CouplingMap


@dataclass(frozen=True)
class Metrics:
    two_qubit: int
    depth: int
    seed: int


@dataclass(frozen=True)
class Result:
    circuit: QuantumCircuit
    metrics: Metrics
    trials: tuple[Metrics, ...]


class Optimizer:
    """Compile a bound, measurement-free circuit on a CX topology."""

    def __init__(self, *, seeds=(0, 1, 2, 3), coupling_map: CouplingMap | None = None):
        self.seeds = tuple(seeds)
        if not self.seeds or any(type(s) is not int or s < 0 for s in self.seeds):
            raise ValueError("Provide at least one non-negative integer seed")
        if len(set(self.seeds)) != len(self.seeds):
            raise ValueError("Duplicate seed")
        self.coupling_map = coupling_map

    def optimize(self, circuit: QuantumCircuit) -> Result:
        """Return the lowest two-qubit count, breaking ties by depth and seed."""
        if circuit.num_clbits or circuit.parameters or not circuit.num_qubits:
            raise ValueError("Expected a bound circuit with qubits and no classical bits")
        if any(op.name in {"measure", "reset", "initialize", "delay", "store"}
               or op.is_control_flow() for op in circuit.data):
            raise ValueError("Only static gate circuits are supported")
        trials = []
        best = None
        for seed in self.seeds:
            out = transpile(circuit, basis_gates=["rz", "sx", "x", "cx"],
                            coupling_map=self.coupling_map, optimization_level=3,
                            seed_transpiler=seed, qubits_initially_zero=False)
            metrics = Metrics(out.count_ops().get("cx", 0), out.depth(), seed)
            trials.append(metrics)
            key = metrics.two_qubit, metrics.depth, seed
            if best is None or key < best[0]:
                best = key, out, metrics
        return Result(best[1], best[2], tuple(trials))
