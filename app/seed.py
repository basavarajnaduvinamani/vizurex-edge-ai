from datetime import date, timedelta

USERS = {
    "owner": ("Ananya", "Owner"),
    "lead": ("Meera", "QA lead"),
    "senior": ("Dev", "Senior inspector"),
    "inspector": ("Kiran", "Inspector"),
    "inspector2": ("Asha", "Inspector"),
}

PARTS = {
    "W-12": ("Flat washer", "Assisting", "Sample qualification signed by Meera and Ananya", "Edge damage", "camera", False, 32, 1),
    "B-40": ("Mounting bracket", "Shadowing", "Collect more evidence before qualification", "Missing hole", "camera", False, 32, 1),
    "S-08": ("Bushing", "Collecting", "8 references and 6 of 10 calibration images", "Bore diameter", "gauge", False, 13, 0),
    "M8": ("Hex nut", "Suspended", "Golden check failed after light change", "Damaged thread", "camera", False, 13, 0),
    "P-3": ("Brake caliper pin", "Manual only", "Critical part. Check every piece fully.", "Surface crack", "by eye", True, None, 0),
    "C-2": ("Spring clip", "Manual", "Part not suitable for camera", "Clip shape", "by eye", False, 13, 0),
}


def seed():
    today = date.today()
    lots = {}
    for i in range(1, 16):
        part = list(PARTS)[(i - 1) % len(PARTS)]
        lots[f"L-{100+i}"] = dict(part=part, day=str(today-timedelta(days=(i-1)%7)),
            qty=120, sampled=32, defects=0, flags=0, status="Accepted", actor="Kiran",
            minutes=6, supplier="Demo Metals", recipe="v3", after=i==10, pieces=[])
    lots["L-111"].update(status="On hold", part="W-12", defects=2, flags=2)
    lots["L-112"].update(status="Failed", part="W-12", defects=2, flags=2,
                          sort=[115, 4, 1], ncr="NCR-01")
    lots["L-113"].update(part="W-12", qty=4, sampled=4, ncr="NCR-01", reinspect="NCR-01")
    lots["L-114"].update(status="Failed", part="B-40", defects=2, flags=3, ncr="NCR-02")
    lots["L-115"].update(part="W-12", status="Ready", sampled=0, flags=0, minutes=None)
    return {
        "lots": lots, "imported": {}, "audit": [], "recipe": "Signed by Meera and Ananya",
        "recipe_draft": None,
        "queue": [{"id": i, "part": p, "call": "Okay", "advice": "Look here"}
                  for i,p in enumerate(["W-12", "W-12", "B-40", "M8"], 1)],
        "waiting": [{"id": 1, "lot": "L-111", "piece": None}],
        "ncrs": {
            "NCR-01": dict(lot="L-112", status="Closed", reinspection="L-113",
                           containment="Rework and check all returned pieces", suggested=False),
            "NCR-02": dict(lot="L-114", status="Open", reinspection=None,
                           containment="Move suspect parts to the hold area", suggested=False),
        },
        "handover": {"day":str(today-timedelta(days=1)), "notes":"L-111 on hold. One piece waiting for a lead. Golden pair passed.",
                     "signed":"Dev", "accepted":None},
    }
