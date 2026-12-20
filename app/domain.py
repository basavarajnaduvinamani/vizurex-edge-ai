"""Lot and NCR rules shared by HTTP handlers and tests."""
from .seed import PARTS

INSPECTORS = {"inspector", "inspector2", "senior", "lead"}
SETTLERS = {"senior", "lead"}


class RuleError(ValueError):
    pass


def require(actor, roles):
    if actor not in roles:
        raise RuleError("This action needs a different role.")


def counts(lot):
    return (sum(p["call"] == "Defect" for p in lot["pieces"]),
            sum(p["call"] is None for p in lot["pieces"]))


def plan(lot):
    if lot.get("reinspect"):
        return lot["qty"], 0
    part = PARTS.get(lot["part"])
    return (part[6] or lot["qty"], part[7]) if part else (lot["qty"], 0)


def decide(state, key, actor):
    require(actor, INSPECTORS)
    lot = state["lots"][key]
    if lot["status"] not in {"Ready", "Checking"}:
        raise RuleError("This lot already has a decision or is on hold.")
    defects, pending = counts(lot)
    if pending or any(w["lot"] == key for w in state["waiting"]):
        raise RuleError("Check all flags and clear the waiting tray for this lot first.")
    n, ac = plan(lot)
    if len(lot["pieces"]) != n:
        raise RuleError("Finish the sample before deciding.")
    lot.update(sampled=n, defects=defects, flags=sum(p["tag"] == "Look here" for p in lot["pieces"]))
    lot["status"] = "On hold" if defects > ac else "Accepted"
    if lot.get("reinspect") and lot["status"] == "Accepted":
        close_ncr(state, lot["reinspect"])


def close_ncr(state, key):
    ncr = state["ncrs"][key]
    linked = state["lots"].get(ncr["reinspection"], {})
    if ncr["status"] != "Containment" or linked.get("status") != "Accepted":
        return
    ncr["status"] = "Closed"


def ncr_from_inspection(state, key, values):
    lot = state["lots"][key]
    if lot["status"] != "Sorting" or lot.get("ncr"):
        raise RuleError("Send this lot to sort first.")
    if sum(values) != lot["qty"] or values[2]:
        raise RuleError("Account for all pieces and resolve the Unsure count before drafting.")
    number = next(f"NCR-{i:02}" for i in range(1,100) if f"NCR-{i:02}" not in state["ncrs"])
    lot.update(status="Failed", sort=values, ncr=number)
    state["ncrs"][number] = dict(lot=key, status="Draft", reinspection=None,
        containment="Move suspect parts to the hold area", suggested=True)
    return number
