"""Unresolved pieces, following pendingSuggestions in deploy/onboarding/platform/domain.mjs."""


def pending_items(conn, lot):
    return conn.execute(
        """SELECT id,seq,'waiting' AS kind FROM piece WHERE plant_id=? AND lot_id=? AND call='unsure'
           AND undone_reason IS NULL UNION ALL
           SELECT NULL,seq,'flag' FROM bench_advice a WHERE a.plant_id=? AND a.lot_id=? AND a.tag='look_here'
             AND NOT EXISTS(SELECT 1 FROM piece p WHERE p.plant_id=a.plant_id AND p.lot_id=a.lot_id AND p.seq=a.seq)
           ORDER BY seq""",
        (lot["plant_id"], lot["id"], lot["plant_id"], lot["id"]),
    ).fetchall()


def pending_message(count):
    return f"{count} {'piece' if count == 1 else 'pieces'} waiting for the lead. Go back."
