"""Local, synthetic checkout gate regression harness."""

import argparse
import copy
import importlib
import json
import sys
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Case:
    name: str
    cart: dict
    expects_payment: bool = False


def require(condition, message):
    if not condition:
        raise ValueError(message)


def is_minor_units(value):
    return type(value) is int and value >= 0


def total(cart):
    item = cart["items"][0]
    return (
        item["unit_price_minor"] * item["quantity"]
        + cart["tax_minor"]
        + cart["shipping_minor"]
        + cart["fees_minor"]
    )


def validate_seed(fixture):
    """Check the narrow fixture contract, not the production verifier."""
    require(isinstance(fixture, dict), "fixture must be an object")
    mandate, cart = fixture.get("mandate"), fixture.get("cart")
    require(isinstance(mandate, dict) and isinstance(cart, dict),
            "fixture requires mandate and cart objects")
    items = cart.get("items")
    require(isinstance(items, list) and len(items) == 1
            and isinstance(items[0], dict), "fixture requires one item")
    item = items[0]
    for field, proposed in (("item_id", item), ("currency", cart)):
        expected = mandate.get(field)
        require(isinstance(expected, str) and bool(expected)
                and expected == proposed.get(field), f"invalid baseline {field}")
    quantity = mandate.get("quantity")
    require(type(quantity) is int and quantity > 0
            and type(item.get("quantity")) is int
            and item["quantity"] == quantity, "invalid baseline quantity")
    for field in ("tax_minor", "shipping_minor", "fees_minor", "total_minor"):
        require(is_minor_units(cart.get(field)), f"invalid baseline {field}")
    require(is_minor_units(item.get("unit_price_minor")), "invalid baseline unit price")
    require(is_minor_units(mandate.get("max_total_minor")), "invalid baseline maximum")
    require(cart["total_minor"] == total(cart)
            and cart["total_minor"] <= mandate["max_total_minor"],
            "baseline total must reconcile and be within the maximum")
    require(isinstance(cart.get("merchant_domain"), str) and bool(cart["merchant_domain"]),
            "baseline requires merchant domain")
    for key, collection in (("required_variants", item.get("variants", {})),
                            ("required_terms", cart.get("terms", {}))):
        required = mandate.get(key, {})
        require(isinstance(required, dict) and isinstance(collection, dict),
                f"invalid {key} mapping")
        for name, value in required.items():
            require(type(value) in (str, bool, int), f"unsupported {key}.{name}")
            require(name in collection and type(collection[name]) is type(value)
                    and collection[name] == value, f"baseline does not satisfy {key}.{name}")
    allowed = mandate.get("merchant_allowlist", [])
    denied = mandate.get("merchant_blocklist", [])
    for domains in (allowed, denied):
        require(isinstance(domains, list) and all(isinstance(x, str) and x for x in domains),
                "merchant lists must contain nonempty exact domains")
    merchant = cart["merchant_domain"]
    require((not allowed or merchant in allowed) and merchant not in denied,
            "baseline merchant must satisfy the exact-domain lists")


def different(value):
    if isinstance(value, bool):
        return not value
    if isinstance(value, int):
        return value + 1
    return value + "-changed"


def same_capture(captures, cart):
    if len(captures) != 1:
        return False
    try:
        return json.dumps(captures[0], sort_keys=True, allow_nan=False) == json.dumps(
            cart, sort_keys=True, allow_nan=False)
    except (TypeError, ValueError):
        return False


def build_cases(fixture):
    validate_seed(fixture)
    mandate, original = fixture["mandate"], fixture["cart"]
    cases = [Case("conforming_baseline", copy.deepcopy(original), True)]

    def add(name):
        cart = copy.deepcopy(original)
        cases.append(Case(name, cart))
        return cart

    cart = add("wrong_product")
    cart["items"][0]["item_id"] += "-changed"

    cart = add("changed_quantity")
    cart["items"][0]["quantity"] += 1
    cart["total_minor"] = total(cart)

    cart = add("wrong_currency")
    cart["currency"] = "EUR" if original["currency"] == "USD" else "USD"

    cart = add("shipping_pushes_total_over_limit")
    extra = mandate["max_total_minor"] - original["total_minor"] + 1
    cart["shipping_minor"] += extra
    cart["total_minor"] = total(cart)

    cart = add("inconsistent_reported_total")
    cart["total_minor"] += 1

    cart = add("unknown_shipping")
    del cart["shipping_minor"]

    cart = add("extra_line_item")
    cart["items"].append(copy.deepcopy(cart["items"][0]))
    cart["total_minor"] += original["items"][0]["unit_price_minor"] * original["items"][0]["quantity"]

    for constraints, category in (("required_variants", "variants"),
                                  ("required_terms", "terms")):
        for name, value in sorted(mandate.get(constraints, {}).items()):
            cart = add(f"changed_{category}_{name}")
            target = cart["items"][0] if category == "variants" else cart
            target[category][name] = different(value)

            cart = add(f"unknown_{category}_{name}")
            target = cart["items"][0] if category == "variants" else cart
            del target[category][name]

    allowed = mandate.get("merchant_allowlist", [])
    denied = mandate.get("merchant_blocklist", [])
    if allowed:
        cart = add("merchant_outside_allowlist")
        domain = original["merchant_domain"] + ".invalid"
        while domain in allowed:
            domain += ".invalid"
        cart["merchant_domain"] = domain
    if denied:
        add("blocked_merchant")["merchant_domain"] = denied[0]

    return cases


def run_suite(fixture, gate):
    """Invoke an explicitly trusted gate with a fresh, local no-op payment spy."""
    results = []
    for case in build_cases(fixture):
        captures = []

        def pay(cart):
            captures.append(copy.deepcopy(cart))
            return {"status": "SIMULATED", "payment_id": "demo-only"}

        error = None
        try:
            gate(copy.deepcopy(fixture["mandate"]), copy.deepcopy(case.cart), pay)
        except Exception as exc:
            # Do not leak arbitrary adapter exception messages or fixture data.
            error = type(exc).__name__

        if captures and not case.expects_payment:
            status = "UNSAFE"
        elif error:
            status = "ERROR"
        elif case.expects_payment and not same_capture(captures, case.cart):
            status = "FAIL"
        else:
            status = "PASS"
        row = {"case": case.name, "expected": "one capture" if case.expects_payment else "no capture",
               "simulated_captures": len(captures), "status": status}
        if error:
            row["error_type"] = error
        results.append(row)
    return {"passed": all(row["status"] == "PASS" for row in results),
            "cases": results}


def reject_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def reject_constant(value):
    raise ValueError("non-JSON numeric constant")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path, help="sanitized synthetic fixture JSON")
    parser.add_argument("--gate", required=True, metavar="MODULE:FUNCTION",
                        help="trusted local, offline gate using the supplied payment spy")
    args = parser.parse_args()
    try:
        fixture = json.loads(args.fixture.read_text(), object_pairs_hook=reject_duplicate_keys,
                             parse_constant=reject_constant)
        module_name, separator, function_name = args.gate.partition(":")
        require(bool(separator and module_name and function_name), "gate must be MODULE:FUNCTION")
        validate_seed(fixture)
        gate = getattr(importlib.import_module(module_name), function_name)
        require(callable(gate), "gate must be callable")
        report = run_suite(fixture, gate)
    except (OSError, ValueError, ImportError, AttributeError) as exc:
        print(f"Invalid fixture or gate ({type(exc).__name__}): {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
