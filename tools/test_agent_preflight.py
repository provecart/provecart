import copy
import io
import json
import runpy
import unittest
from pathlib import Path

MODULE = runpy.run_path(str(Path(__file__).with_name("agent-preflight.py")))
check, demo, load_payload = (MODULE[name] for name in ("preflight", "demo", "load_payload"))


class LocalPreflightTests(unittest.TestCase):
    def setUp(self):
        self.payload = demo()
        self.payload["cart"]["shipping_minor"] = 100
        self.payload["cart"]["total_minor"] = 4950

    def assert_status(self, status):
        result = check(self.payload)
        self.assertEqual(status, result["status"], result)
        self.assertFalse(result["payment_authorized"])

    def test_valid_explicit_fields(self):
        self.assert_status("PRECHECK_OK")

    def test_all_in_total(self):
        self.payload = demo()
        self.assert_status("BLOCK")

    def test_wrong_variant(self):
        self.payload["cart"]["items"][0]["variants"]["size"] = "M"
        self.assert_status("BLOCK")

    def test_missing_variant(self):
        del self.payload["cart"]["items"][0]["variants"]
        self.assert_status("REVIEW")

    def test_wrong_id(self):
        self.payload["cart"]["items"][0]["item_id"] = "OTHER"
        self.assert_status("BLOCK")

    def test_quantity(self):
        self.payload["cart"]["items"][0]["quantity"] = 2
        self.assert_status("BLOCK")

    def test_extra_item(self):
        self.payload["cart"]["items"].append(copy.deepcopy(self.payload["cart"]["items"][0]))
        self.assert_status("BLOCK")

    def test_wrong_currency(self):
        self.payload["cart"]["currency"] = "EUR"
        self.assert_status("BLOCK")

    def test_miscalculated_total(self):
        self.payload["cart"]["total_minor"] = 100
        self.assert_status("BLOCK")

    def test_missing_fee(self):
        del self.payload["cart"]["fees_minor"]
        self.assert_status("REVIEW")

    def test_bool_rejected_as_quantity(self):
        self.payload["cart"]["items"][0]["quantity"] = True
        self.assert_status("REVIEW")

    def test_blocklisted_domain(self):
        self.payload["mandate"]["merchant_blocklist"] = ["SHOP.EXAMPLE.COM."]
        self.assert_status("BLOCK")

    def test_lookalike_merchant(self):
        self.payload["cart"]["merchant_domain"] = "shop.example.com.evil.example"
        self.assert_status("BLOCK")

    def test_subscription_mismatch(self):
        self.payload["cart"]["terms"]["subscription"] = True
        self.assert_status("BLOCK")

    def test_unknown_constraint(self):
        self.payload["mandate"]["delivery_date"] = "2027-01-01"
        self.assert_status("REVIEW")

    def test_malformed(self):
        self.payload = []
        self.assert_status("REVIEW")

    def test_duplicate_json(self):
        with self.assertRaises(ValueError):
            load_payload(io.StringIO('{"cart":{},"cart":{}}'))

    def test_non_json_constant(self):
        with self.assertRaises(ValueError):
            load_payload(io.StringIO('{"x":NaN}'))


if __name__ == "__main__":
    unittest.main()
