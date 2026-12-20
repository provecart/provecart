"""Synthetic gates for demonstrating the harness; neither is a live verifier."""

import json
from pathlib import Path


def budget_only(mandate, cart, pay):
    """Illustratively unsafe gate that trusts a reported total."""
    if cart["total_minor"] <= mandate["max_total_minor"]:
        pay(cart)


def exact_fixture_only(mandate, cart, pay):
    """A deliberately narrow fixture-only gate for the passing demo."""
    fixture = json.loads(Path(__file__).with_name("fixture.json").read_text())
    if mandate == fixture["mandate"] and cart == fixture["cart"]:
        pay(cart)
