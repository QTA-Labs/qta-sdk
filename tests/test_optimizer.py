import unittest

from qiskit import QuantumCircuit
from qiskit.circuit import Parameter
from qiskit.quantum_info import Operator
from qiskit.transpiler import CouplingMap

from qta_sdk import Optimizer


class TestOptimizer(unittest.TestCase):
    def test_candidate(self):
        qc = QuantumCircuit(4)
        qc.h(2)
        qc.cx(0, 3)
        qc.cx(2, 0)
        qc.ry(0.35, 3)
        original = qc.copy()
        result = Optimizer(seeds=[3, 1], coupling_map=CouplingMap.from_line(4)).optimize(qc)
        self.assertEqual(original, qc)
        self.assertTrue(Operator.from_circuit(result.circuit).equiv(Operator(qc)))
        self.assertEqual([x.seed for x in result.trials], [3, 1])
        self.assertEqual(result.metrics, min(result.trials,
                         key=lambda r: (r.two_qubit, r.depth, r.seed)))
        self.assertEqual(result.circuit.count_ops().get("cx", 0), result.metrics.two_qubit)

    def test_invalid_seeds(self):
        for seeds in ([], [1, 1], [-1], [True]):
            with self.assertRaises(ValueError):
                Optimizer(seeds=seeds)

    def test_invalid_circuit(self):
        qc = QuantumCircuit(1)
        qc.rx(Parameter("angle"), 0)
        reset = QuantumCircuit(1)
        reset.reset(0)
        for circuit in (QuantumCircuit(), QuantumCircuit(1, 1), qc, reset):
            with self.assertRaises(ValueError):
                Optimizer().optimize(circuit)

    def test_tie(self):
        result = Optimizer(seeds=[5, 0]).optimize(QuantumCircuit(2))
        self.assertEqual(result.metrics.seed, 0)
        self.assertEqual(result.metrics.two_qubit, 0)
