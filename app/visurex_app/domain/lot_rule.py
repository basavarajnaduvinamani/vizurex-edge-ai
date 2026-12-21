"""Pure rule for a lot with confirmed defect counts and a fixed allowance."""


def lot_outcome(confirmed_defects: int, allowed: int) -> tuple[str, str]:
    prefix = f"{confirmed_defects} {'defect' if confirmed_defects == 1 else 'defects'}, {allowed} allowed"
    if confirmed_defects > allowed:
        return "sort_required", f"{prefix}. The plan says to sort this lot."
    return "within_plan", f"{prefix}. The lot is within plan."
