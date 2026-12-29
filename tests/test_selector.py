import unittest
from unittest.mock import patch

from qiskit import QuantumCircuit

from qta_sdk import NoCandidateError, Optimizer


class SelectorTests(unittest.TestCase):
    def setUp(self):
        self.optimizer = Optimizer(seeds=[2, 0, 1])
        self.source = QuantumCircuit(2)
        self.source.cx(0, 1)

    def choose(self, index, verify=lambda a, b: True, budget=10**11):
        return self.optimizer.optimize(self.source, selector=lambda trials, limit: index,
                                       verify=verify, budget_ns=budget)

    def test_invalid_choice(self):
        for index in (-1, 3, True, 0.0):
            with self.assertRaises(ValueError):
                self.choose(index)
        with self.assertRaises(NoCandidateError):
            self.choose(None)
        with self.assertRaises(NoCandidateError):
            self.choose(0, lambda a, b: False)
        with self.assertRaises(TypeError):
            self.choose(0, lambda a, b: 1)

    def test_required_inputs(self):
        with self.assertRaises(ValueError):
            self.optimizer.optimize(self.source, selector=lambda *_: 0)
        with self.assertRaises(ValueError):
            self.optimizer.optimize(self.source, budget_ns=3)
        for budget in (True, 0, -1, 2**64):
            with self.assertRaises(ValueError):
                self.choose(0, budget=budget)

    def test_deadline(self):
        with patch("qta_sdk.perf_counter_ns", side_effect=[100, 104, 110]):
            result = self.choose(1, budget=10)
        self.assertEqual([x.cumulative_ns for x in result.audit], [4, 10])
        self.assertEqual(result.metrics.seed, 0)
        with patch("qta_sdk.perf_counter_ns", side_effect=[10, 21]):
            with self.assertRaises(NoCandidateError):
                self.choose(0, budget=10)

    def test_verifier_receives_copies(self):
        def verify(a, b):
            a.clear()
            b.clear()
            return True
        result = self.choose(0, verify)
        self.assertEqual(len(self.source.data), 1)
        self.assertEqual(result.circuit.count_ops()["cx"], 1)

    def test_compiler_requires_verification(self):
        with self.assertRaises(ValueError):
            self.optimizer.optimize(self.source, compiler=lambda *_: self.source)

    def test_compiler_validates_output(self):
        from qiskit.transpiler import CouplingMap
        graph = CouplingMap.from_line(3)
        optimizer = Optimizer(seeds=[1], coupling_map=graph)
        for mode in ("edge", "basis"):
            def compile_invalid(q, cm, seed, step):
                q.clear()
                invalid = QuantumCircuit(3)
                if mode == "edge":
                    invalid.cx(0, 2)
                else:
                    invalid.h(1)
                return invalid
            with self.assertRaises(ValueError):
                optimizer.optimize(self.source, compiler=compile_invalid, verify=lambda *_: True,
                                   selector=lambda *_: 0, budget_ns=10**9)
        self.assertEqual(len(self.source.data), 1)
