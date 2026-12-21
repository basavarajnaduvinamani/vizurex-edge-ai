"""Unresolved pieces, following pendingSuggestions in deploy/onboarding/platform/domain.mjs."""


def pending_items(conn, lot):
    return conn.execute(
        """SELECT id,seq FROM piece WHERE plant_id=? AND lot_id=? AND call='unsure'
           AND undone_reason IS NULL ORDER BY seq""",
        (lot["plant_id"], lot["id"]),
    ).fetchall()


def pending_message(count):
    return f"{count} {'piece' if count == 1 else 'pieces'} waiting for the lead. Go back."
