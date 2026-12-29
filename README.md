# QTA SDK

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
