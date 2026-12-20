#!/usr/bin/env python3
"""ProveCart local preflight: an offline, unsigned, single-product sanity check.

No network, credentials, signatures, payment permissions, or certification.
See agent-preflight.md for the closed input contract and limitations.
"""
import argparse
import json
import re
import sys
from typing import Any

MANDATE_FIELDS = {"item_id", "quantity", "currency", "max_total_minor",
                  "required_variants", "required_terms", "merchant_allowlist",
                  "merchant_blocklist"}
CART_FIELDS = {"items", "currency", "merchant_domain", "tax_minor",
               "shipping_minor", "fees_minor", "total_minor", "terms"}
ITEM_FIELDS = {"item_id", "quantity", "unit_price_minor", "variants"}
DOMAIN = re.compile(r"(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")
CURRENCY = re.compile(r"^[A-Z]{3}$")


def nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip()) and value == value.strip()


def money(value: Any) -> bool:
    return type(value) is int and value >= 0


def positive(value: Any) -> bool:
    return type(value) is int and value > 0


def domain(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    normalized = value.lower().removesuffix(".")
    return normalized if DOMAIN.fullmatch(normalized) else None


def scalar(value: Any) -> bool:
    return type(value) in (str, bool, int)


def equal(a: Any, b: Any) -> bool:
    return type(a) is type(b) and a == b


def preflight(payload: Any) -> dict:
    findings: list[dict] = []

    def add(level: str, field: str, reason: str) -> None:
        findings.append({"level": level, "field": field, "reason": reason})

    def result() -> dict:
        levels = {f["level"] for f in findings}
        status = "BLOCK" if "BLOCK" in levels else "REVIEW" if findings else "PRECHECK_OK"
        return {
            "status": status,
            "kind": "local_unsigned_preflight",
            "payment_authorized": False,
            "findings": findings,
        }

    def object_fields(value: Any, allowed: set[str], field: str) -> dict:
        if not isinstance(value, dict):
            add("REVIEW", field, "Required object is missing or invalid.")
            return {}
        for key in sorted(set(value) - allowed):
            add("REVIEW", f"{field}.{key}", "Unsupported field; its meaning was not checked.")
        return value

    def required(obj: dict, key: str, validation, prefix: str) -> Any:
        value = obj.get(key)
        if not validation(value):
            add("REVIEW", f"{prefix}.{key}", "Required field is missing or invalid.")
            return None
        return value

    def compare(expected: Any, actual: Any, field: str) -> None:
        if expected is not None and actual is not None and not equal(expected, actual):
            add("BLOCK", field, "Submitted value does not match the stated requirement.")

    def constraints(mandate: dict, cart: dict, key: str, actual_key: str, prefix: str) -> None:
        target = mandate.get(key, {})
        actual = cart.get(actual_key)
        if not isinstance(target, dict) or any(not nonempty(k) or not scalar(v) for k, v in target.items()):
            add("REVIEW", f"mandate.{key}", "Constraints must be a mapping of explicit scalar values.")
            return
        if not target:
            return
        if not isinstance(actual, dict):
            add("REVIEW", f"{prefix}.{actual_key}", "Required attributes are not supplied.")
            return
        for field, expected in sorted(target.items()):
            name = f"{prefix}.{actual_key}.{field}"
            if field not in actual or not scalar(actual[field]):
                add("REVIEW", name, "Required attribute is missing or invalid.")
            else:
                compare(expected, actual[field], name)

    root = object_fields(payload, {"mandate", "cart"}, "input")
    mandate = object_fields(root.get("mandate"), MANDATE_FIELDS, "mandate")
    cart = object_fields(root.get("cart"), CART_FIELDS, "cart")
    item_id = required(mandate, "item_id", nonempty, "mandate")
    quantity = required(mandate, "quantity", positive, "mandate")
    max_total = required(mandate, "max_total_minor", money, "mandate")
    currency_check = lambda value: isinstance(value, str) and bool(CURRENCY.fullmatch(value))
    expected_currency = required(mandate, "currency", currency_check, "mandate")
    actual_currency = required(cart, "currency", currency_check, "cart")
    compare(expected_currency, actual_currency, "cart.currency")

    merchant = required(cart, "merchant_domain", lambda v: domain(v) is not None, "cart")
    actual_domain = domain(merchant)
    for key, allowed in (("merchant_allowlist", True), ("merchant_blocklist", False)):
        values = mandate.get(key, [])
        if not isinstance(values, list) or any(domain(v) is None for v in values):
            add("REVIEW", f"mandate.{key}", "Expected a list of valid merchant domains.")
            continue
        normalized = {domain(v) for v in values}
        if actual_domain is not None and normalized:
            if (allowed and actual_domain not in normalized) or (not allowed and actual_domain in normalized):
                add("BLOCK", "cart.merchant_domain", f"Merchant violates {key}.")

    items = cart.get("items")
    qty = unit = None
    if not isinstance(items, list):
        add("REVIEW", "cart.items", "Expected an array of line items.")
    elif len(items) != 1:
        add("BLOCK", "cart.items", "This single-product mandate requires exactly one line item.")
    else:
        item = object_fields(items[0], ITEM_FIELDS, "cart.items[0]")
        actual_id = required(item, "item_id", nonempty, "cart.items[0]")
        qty = required(item, "quantity", positive, "cart.items[0]")
        unit = required(item, "unit_price_minor", money, "cart.items[0]")
        compare(item_id, actual_id, "cart.items[0].item_id")
        compare(quantity, qty, "cart.items[0].quantity")
        constraints(mandate, item, "required_variants", "variants", "cart.items[0]")

    constraints(mandate, cart, "required_terms", "terms", "cart")
    amounts = {
        key: required(cart, key, money, "cart")
        for key in ("tax_minor", "shipping_minor", "fees_minor", "total_minor")
    }
    total = amounts["total_minor"]
    same_currency = expected_currency is not None and expected_currency == actual_currency
    if same_currency and max_total is not None and total is not None and total > max_total:
        add("BLOCK", "cart.total_minor", "Grand total exceeds the stated ceiling.")
    if qty is not None and unit is not None and all(v is not None for v in amounts.values()):
        computed = qty * unit + amounts["tax_minor"] + amounts["shipping_minor"] + amounts["fees_minor"]
        if computed != total:
            add("BLOCK", "cart.total_minor", "Grand total does not equal the item subtotal plus all supplied charges.")
        if same_currency and max_total is not None and computed > max_total and (total is None or total <= max_total):
            add("BLOCK", "cart.total_minor", "Computed total exceeds the stated ceiling.")
    return result()


def no_duplicates(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON field: {key}")
        result[key] = value
    return result


def invalid_constant(value):
    raise ValueError(f"Invalid JSON number: {value}")


def load_payload(stream):
    return json.load(stream, object_pairs_hook=no_duplicates, parse_constant=invalid_constant)


def demo() -> dict:
    return {
        "mandate": {
            "item_id": "FILTER-XL", "quantity": 1, "currency": "USD",
            "max_total_minor": 5000, "required_variants": {"size": "XL"},
            "required_terms": {"subscription": False},
            "merchant_allowlist": ["shop.example.com"],
        },
        "cart": {
            "items": [{"item_id": "FILTER-XL", "quantity": 1, "unit_price_minor": 4500,
                       "variants": {"size": "XL"}}],
            "currency": "USD", "merchant_domain": "shop.example.com",
            "tax_minor": 350, "shipping_minor": 650, "fees_minor": 0,
            "total_minor": 5500, "terms": {"subscription": False},
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", nargs="?", help="Input JSON file (default: stdin)")
    parser.add_argument("--demo", action="store_true", help="Synthetic over-budget example")
    args = parser.parse_args()
    if args.demo and args.file:
        parser.error("--demo and file are mutually exclusive")
    try:
        if args.demo:
            payload = demo()
        elif args.file:
            with open(args.file, encoding="utf-8") as stream:
                payload = load_payload(stream)
        else:
            payload = load_payload(sys.stdin)
        output = preflight(payload)
    except (ValueError, OSError, RecursionError) as exc:
        output = {"status": "REVIEW", "kind": "local_unsigned_preflight",
                  "payment_authorized": False, "findings": [{"level": "REVIEW",
                  "field": "input", "reason": f"Unable to read valid JSON: {type(exc).__name__}"}]}
    print(json.dumps(output, indent=2))
    return {"PRECHECK_OK": 0, "BLOCK": 1, "REVIEW": 2}[output["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
