"""Local selection of Qiskit compilation candidates."""
from collections.abc import Callable
from dataclasses import dataclass
from time import perf_counter_ns
from typing import Protocol

from qiskit import QuantumCircuit, transpile
from qiskit.transpiler import CouplingMap


@dataclass(frozen=True)
class Metrics:
    two_qubit: int
    depth: int
    seed: int


@dataclass(frozen=True)
class Trial:
    metrics: Metrics
    cumulative_ns: int
    verified: bool


class Compiler(Protocol):
    def __call__(self, source: QuantumCircuit, topology: CouplingMap | None,
                 seed: int, step: int) -> QuantumCircuit:
        """Compile a copy to the SDK basis, including its final layout."""
        ...


class Selector(Protocol):
    def __call__(self, trials: tuple[Trial, ...], budget_ns: int) -> int | None:
        """Return the index of a verified in-budget trial, or None."""
        ...


class NoCandidateError(RuntimeError):
    """The selector did not return an eligible circuit."""


@dataclass(frozen=True)
class Result:
    circuit: QuantumCircuit
    metrics: Metrics
    trials: tuple[Metrics, ...]
    audit: tuple[Trial, ...] = ()


class Optimizer:
    """Compile a bound, measurement-free circuit on a CX topology."""

    def __init__(self, *, seeds=(0, 1, 2, 3), coupling_map: CouplingMap | None = None):
        self.seeds = tuple(seeds)
        if not self.seeds or any(type(s) is not int or s < 0 for s in self.seeds):
            raise ValueError("Provide at least one non-negative integer seed")
        if len(set(self.seeds)) != len(self.seeds):
            raise ValueError("Duplicate seed")
        self.coupling_map = coupling_map

    def optimize(self, circuit: QuantumCircuit, *, selector: Selector | None = None,
                 verify: Callable[[QuantumCircuit, QuantumCircuit], bool] | None = None,
                 budget_ns: int | None = None, compiler: Compiler | None = None) -> Result:
        """Rank by CX count, depth and seed or use an explicit verified selector."""
        if circuit.num_clbits or circuit.parameters or not circuit.num_qubits:
            raise ValueError("Expected a bound circuit with qubits and no classical bits")
        if any(op.name in {"measure", "reset", "initialize", "delay", "store"}
               or op.is_control_flow() for op in circuit.data):
            raise ValueError("Only static gate circuits are supported")
        if compiler is not None and (not callable(compiler) or selector is None):
            raise ValueError("A custom compiler requires verified selection")
        if selector is None:
            if verify is not None or budget_ns is not None:
                raise ValueError("Verification and budget require a selector")
        elif not callable(selector) or not callable(verify) or type(budget_ns) is not int or not (
                0 < budget_ns < 2**64):
            raise ValueError("Provide a selector, a verifier and a positive uint64 budget")
        trials = []
        audit = []
        circuits = []
        start = perf_counter_ns()
        best = None
        for step, seed in enumerate(self.seeds):
            if compiler is None:
                out = transpile(circuit, basis_gates=["rz", "sx", "x", "cx"],
                                coupling_map=self.coupling_map, optimization_level=3,
                                seed_transpiler=seed, qubits_initially_zero=False)
            else:
                from copy import deepcopy
                out = compiler(circuit.copy(), deepcopy(self.coupling_map), seed, step)
                if (not isinstance(out, QuantumCircuit) or out.num_clbits or out.parameters
                        or out.num_qubits < circuit.num_qubits
                        or set(out.count_ops()) - {"rz", "sx", "x", "cx", "barrier"}):
                    raise ValueError("Unsupported compiler output")
                if self.coupling_map is not None:
                    edges = set(self.coupling_map.get_edges())
                    if out.num_qubits > self.coupling_map.size() or any(
                        tuple(out.find_bit(q).index for q in inst.qubits) not in edges
                        for inst in out.data if inst.name == "cx"
                    ):
                        raise ValueError("Compiler output violates connectivity")
            metrics = Metrics(out.count_ops().get("cx", 0), out.depth(), seed)
            trials.append(metrics)
            if selector is not None:
                verified = verify(circuit.copy(), out.copy())
                if type(verified) is not bool:
                    raise TypeError("Verifier must return bool")
                elapsed = perf_counter_ns() - start
                audit.append(Trial(metrics, elapsed, verified))
                circuits.append(out)
                if elapsed >= budget_ns:
                    break
                continue
            key = metrics.two_qubit, metrics.depth, seed
            if best is None or key < best[0]:
                best = key, out, metrics
        if selector is not None:
            index = selector(tuple(audit), budget_ns)
            if index is None:
                raise NoCandidateError("No verified candidate selected")
            if type(index) is not int or not 0 <= index < len(audit):
                raise ValueError("Invalid selector index")
            choice = audit[index]
            if not choice.verified or choice.cumulative_ns > budget_ns:
                raise NoCandidateError("Unverified or late selection")
            return Result(circuits[index], choice.metrics, tuple(trials), tuple(audit))
        return Result(best[1], best[2], tuple(trials))
