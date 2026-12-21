"""Permissions for the plant roles in FINAL_PLAN section 2."""

INSPECT = frozenset({"inspect", "sort", "blind_label", "practice"})
ROLE_PERMISSIONS = {
    "inspector": INSPECT,
    "senior": INSPECT | {"settle", "handover"},
    "lead": frozenset({
        "manage_users", "manage_parts", "decide_held_lot", "reopen_lot", "qualify",
        "approve_recipe", "manage_ncr", "place_seed", "read_audit",
    }),
    "owner": frozenset({"read_weekly", "read_audit", "cosign_qualification"}),
    "setup": frozenset({"manage_users", "station_setup", "restore", "apply_updates"}),
}


def permits(role: str, action: str, *, is_author: bool = False) -> bool:
    if action == "approve_recipe" and is_author:
        return False
    return action in ROLE_PERMISSIONS.get(role, ())
