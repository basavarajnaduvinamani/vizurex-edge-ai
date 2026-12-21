from datetime import timedelta

from .visurex_app.demo.reset import demo_day

USERS = {
    "owner": ("Ananya", "Owner"),
    "lead": ("Meera", "QA lead"),
    "senior": ("Dev", "Senior inspector"),
    "inspector": ("Kiran", "Inspector"),
    "inspector2": ("Asha", "Inspector"),
}
ROLE_HELP = {
    "owner": "Reviews weekly reports and co-signs qualifications.",
    "lead": "Decides held lots, approves records and manages re-inspection.",
    "senior": "Checks pieces, settles disagreements and signs handover.",
    "inspector": "Checks pieces, cannot reject lots.",
    "inspector2": "Checks pieces, cannot reject lots.",
}


def sample_history(key, today):
    steps = {
        "NCR-01": [("Draft","Kiran",3,"08:30"),("Open","Meera",3,"08:45"),
                   ("Containment","Meera",3,"09:00"),("Closed","Kiran",2,"10:15")],
        "NCR-02": [("Draft","Asha",1,"11:20"),("Open","Meera",1,"11:45")],
    }
    return [{"status": status, "who": who, "when": f"{today-timedelta(days=days)} {time} (sample)"}
            for status, who, days, time in steps.get(key, [])]

PARTS = {
    "W-12": ("Flat washer", "Assisting", "Sample qualification signed by Meera and Ananya", "Edge damage", "camera", False, 32, 1),
    "B-40": ("Mounting bracket", "Shadowing", "Collect more evidence before qualification", "Missing hole", "camera", False, 32, 1),
    "S-08": ("Bushing", "Collecting", "8 references and 6 of 10 calibration images", "Bore diameter", "gauge", False, 13, 0),
    "M8": ("Hex nut", "Suspended", "Golden check failed after light change", "Damaged thread", "camera", False, 13, 0),
    "P-3": ("Brake caliper pin", "Manual only", "Critical part. Check every piece fully.", "Surface crack", "by eye", True, None, 0),
    "C-2": ("Spring clip", "Manual", "Part not suitable for camera", "Clip shape", "by eye", False, 13, 0),
    "FL-1": ("Flange", "Manual", "Manual sample part", "Edge damage", "by eye", False, 13, 0),
    "AX-2": ("Axle spacer", "Manual", "Manual sample part", "Length", "gauge", False, 13, 0),
    "CP-3": ("Cap plate", "Manual", "Manual sample part", "Missing hole", "by eye", False, 13, 0),
    "SR-4": ("Seal retainer", "Manual", "Manual sample part", "Bore", "gauge", False, 13, 0),
    "WH-5": ("Wheel shim", "Manual", "Manual sample part", "Flatness", "gauge", False, 13, 0),
    "FK-6": ("Flat key", "Manual", "Manual sample part", "Surface crack", "by eye", False, 13, 0),
}


def seed():
    today = demo_day()
    lots = {}
    for i in range(1, 16):
        part = list(PARTS)[(i - 1) % len(PARTS)]
        lots[f"L-{100+i}"] = dict(part=part, day=str(today-timedelta(days=(i-1)%14)),
            qty=120, sampled=32, defects=0, flags=0, status="Accepted", actor="Kiran",
            minutes=6, supplier="Demo Metals", recipe="v3", after=i==10, pieces=[])
    lots["L-111"].update(status="On hold", part="W-12", defects=2, flags=2)
    lots["L-112"].update(status="Failed", part="W-12", defects=2, flags=2,
                          sort=[115, 4, 1], ncr="NCR-01")
    lots["L-113"].update(part="W-12", qty=4, sampled=4, ncr="NCR-01", reinspect="NCR-01")
    lots["L-114"].update(status="Failed", part="B-40", defects=2, flags=3, ncr="NCR-02")
    lots["L-115"].update(part="W-12", status="Ready", sampled=0, flags=0, minutes=None)
    lots["L-116"] = dict(lots["L-111"], part="B-40")
    return {
        "lots": lots, "imported": {}, "audit": [], "recipe": "Signed by Meera and Ananya",
        "recipe_draft": None,
        "queue": [{"id": i, "part": p, "call": "Okay", "advice": "Look here"}
                  for i,p in enumerate(["W-12", "W-12", "B-40", "M8"], 1)],
        "waiting": [{"id": 1, "lot": "L-111", "piece": None}],
        "ncrs": {
            "NCR-01": dict(lot="L-112", status="Closed", reinspection="L-113",
                           containment="Rework and check all returned pieces", suggested=False,
                           history=sample_history("NCR-01", today)),
            "NCR-02": dict(lot="L-114", status="Open", reinspection=None,
                           containment="Move suspect parts to the hold area", suggested=False,
                           history=sample_history("NCR-02", today)),
        },
        "handover": {"day":str(today-timedelta(days=1)), "notes":"L-111 on hold. One piece waiting for a lead. Golden pair passed.",
                     "signed":"Dev", "accepted":None},
    }
