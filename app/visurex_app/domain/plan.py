"""Sampling plan for the manual bench."""

from typing import Mapping


def sample_size(part: Mapping, quantity: int) -> int:
    return quantity if part["plan_kind"] == "all" else min(quantity, part["sample_n"])


def allowance(part: Mapping, quantity: int) -> int:
    if part["plan_kind"] == "all":
        return 0
    return min(part["accept_ac"], sample_size(part, quantity) - 1)
