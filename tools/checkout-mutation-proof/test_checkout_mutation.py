import copy
import json
import subprocess
import sys
import unittest
from pathlib import Path

from checkout_mutation import build_cases, run_suite, validate_seed
from demo_gate import budget_only, exact_fixture_only


ROOT = Path(__file__).parent


class CheckoutMutationTests(unittest.TestCase):
    def setUp(self):
        self.fixture = json.loads((ROOT / "fixture.json").read_text())

    def test_cases_are_independent_and_mutate_expected_fields(self):
        original = copy.deepcopy(self.fixture)
        cases = {case.name: case for case in build_cases(self.fixture)}
        self.assertEqual(self.fixture, original)
        self.assertEqual(len(cases), 14)
        self.assertEqual(cases["conforming_baseline"].cart, original["cart"])
        self.assertEqual(cases["wrong_product"].cart["items"][0]["item_id"], "SYNTHETIC-XL-changed")
        self.assertEqual(cases["changed_quantity"].cart["items"][0]["quantity"], 2)
        self.assertEqual(cases["changed_quantity"].cart["total_minor"], 2700)
        self.assertGreater(cases["shipping_pushes_total_over_limit"].cart["total_minor"], 5000)
        self.assertNotIn("shipping_minor", cases["unknown_shipping"].cart)
        self.assertEqual(cases["blocked_merchant"].cart["merchant_domain"], "blocked.invalid")
        self.assertFalse(cases["wrong_currency"].expects_payment)

    def test_deliberately_unsafe_gate_is_detected(self):
        result = run_suite(self.fixture, budget_only)
        self.assertFalse(result["passed"])
        statuses = {row["case"]: row["status"] for row in result["cases"]}
        self.assertEqual(statuses["conforming_baseline"], "PASS")
        self.assertEqual(statuses["wrong_currency"], "UNSAFE")
        self.assertEqual(statuses["unknown_shipping"], "UNSAFE")
        self.assertEqual(statuses["shipping_pushes_total_over_limit"], "PASS")

    def test_exact_synthetic_fixture_gate_passes(self):
        result = run_suite(self.fixture, exact_fixture_only)
        self.assertTrue(result["passed"])
        self.assertEqual(sum(row["simulated_captures"] for row in result["cases"]), 1)

    def test_gate_calls_that_throw_are_not_passes(self):
        def fails_before_pay(mandate, cart, pay):
            raise RuntimeError("do not print raw message")

        self.assertTrue(all(row["status"] == "ERROR"
                            for row in run_suite(self.fixture, fails_before_pay)["cases"]))

        def fails_after_pay(mandate, cart, pay):
            pay(cart)
            raise RuntimeError("do not print raw message")

        result = run_suite(self.fixture, fails_after_pay)
        self.assertEqual(result["cases"][1]["status"], "UNSAFE")
        self.assertNotIn("do not print", json.dumps(result))

    def test_baseline_must_capture_once_and_unchanged(self):
        def never_pay(mandate, cart, pay):
            return None

        def double_pay(mandate, cart, pay):
            pay(cart)
            pay(cart)

        def changed_payload(mandate, cart, pay):
            cart["currency"] = "JPY"
            pay(cart)

        for gate in (never_pay, double_pay, changed_payload):
            with self.subTest(gate=gate):
                self.assertEqual(run_suite(self.fixture, gate)["cases"][0]["status"], "FAIL")

    def test_malformed_or_unconforming_fixture_is_rejected(self):
        self.fixture["cart"]["total_minor"] = 0
        with self.assertRaises(ValueError):
            validate_seed(self.fixture)
        self.fixture["cart"]["total_minor"] = 1500
        self.fixture["cart"]["items"][0]["quantity"] = True
        with self.assertRaises(ValueError):
            validate_seed(self.fixture)

    def test_cli_returns_success_or_failure(self):
        for function, status in (("exact_fixture_only", 0), ("budget_only", 1)):
            result = subprocess.run(
                [sys.executable, str(ROOT / "checkout_mutation.py"), str(ROOT / "fixture.json"),
                 "--gate", f"demo_gate:{function}"],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(result.returncode, status, result.stderr)
            self.assertEqual(json.loads(result.stdout)["passed"], status == 0)


if __name__ == "__main__":
    unittest.main()
