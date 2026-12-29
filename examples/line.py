from qiskit import QuantumCircuit
from qiskit.transpiler import CouplingMap

from qta_sdk import Optimizer

circuit = QuantumCircuit(4)
circuit.h(0)
for i in (3, 1, 2):
    circuit.cx(0, i)
result = Optimizer(coupling_map=CouplingMap.from_line(4)).optimize(circuit)
print(result.metrics)
