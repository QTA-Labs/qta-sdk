# QTA SDK

[![Checks](https://github.com/QTA-Labs/qta-sdk/actions/workflows/checks.yml/badge.svg)](https://github.com/QTA-Labs/qta-sdk/actions/workflows/checks.yml)

Run a local search over Qiskit seeds and inspect the winning circuit, its layout and trial metrics.

[Try Studio](https://qta-labs.github.io/qta-studio/) · [SDK](https://github.com/QTA-Labs/qta-sdk) · [Benchmarks](https://github.com/QTA-Labs/qta-benchmarks) · [Ask a question](https://github.com/QTA-Labs/qta-studio/discussions)

## Quick start

Local Python prototype for comparing Qiskit optimization-level-3 candidates.
It runs a fixed set of seeds and selects the smallest CX count, then the
lowest circuit depth and seed. It needs no credentials or remote service.

Use Python 3.12 in a virtual environment. From this directory run

```sh
python -m pip install .
python examples/line.py
python -m unittest discover -s tests
```

The example routes a four-qubit circuit onto a line. Pass a Qiskit
CouplingMap to Optimizer for another topology or omit it for unrestricted
connectivity. The result retains Qiskit's layout and all trial metrics.
Use bound static gate circuits without measurements. Compilation assumes
arbitrary input states. The target basis is RZ, SX, X and CX.

This development version implements a baseline for local experiments.
It does not submit hardware jobs or claim improvements over repeated O3.
The package is installed from this checkout. No registry release is required.

## Optional selector contract v1

The original optimize(circuit) path still streams candidates. To use a
local selector, pass three keyword arguments to optimize.

- `verify(original, compiled)` receives circuit copies and returns a Python
  bool. The caller must handle layouts, ancillary wires and phase semantics.
- `budget_ns` is a positive uint64 cumulative compilation and verification
  budget. A running trial can overrun it. Late trials cannot win. The
  selector call itself is outside this budget.
- `selector(trials, budget_ns)` receives immutable Trial records with
  metrics, cumulative_ns and verified. Return a zero-based index or None.

With this interface the SDK retains compiled candidates in memory. It
rejects invalid indices and raises NoCandidateError for abstention, late
or unverified choices. The caller may retain the source on failure.
Result.audit records the timed trials. No circuits are sent to the selector.

## License

[Apache License 2.0](LICENSE)

### Optional local compiler

In verified mode, pass a trusted callable as `compiler=`. Its arguments
are copies of the input circuit and topology, the requested seed and the
zero-based trial number. Return a Qiskit circuit with its layout in the
RZ/SX/X/CX basis. The SDK checks gate names and directed CX edges before
calling the verifier. These checks do not prove semantic equivalence.
The compiler runs locally and can see the circuit, unlike the selector.
