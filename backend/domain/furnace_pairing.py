"""Receive an unlabeled same-furnace felt batch and match its curves to weighed boxes.

Curves arrive without a box number. Every box records its dry tare and the gross
mass on entering and leaving the furnace. Same-material witness runs estimate the
total residual water at each end of a curve; that estimate is paired against the
weighed water so one curve belongs to one box. Close weights may recommend a box,
but an ambiguous or distant curve is left blank for a volunteer to claim. The
curve decides dry or hold only after a claim, and every claim re-pairs the rest.
"""
from core.errors import DomainError
from domain.component_model import total_residual_curve
from domain.drying_references import traces
from domain.tray_inventory import tray

MATCH_TOLERANCE_G = 1.0
AMBIGUITY_MARGIN_G = 0.2
DRY_TAIL_TOTAL_G = 1.2
DRY_BOX_WATER_G = 1.5

BLANK_AMBIGUOUS = "ambiguous_weights"
BLANK_NO_FREE_BOX = "no_unclaimed_box"
BLANK_TOO_FAR = "no_box_within_tolerance"


def _batch(conn, code, lock=False):
    query = "SELECT * FROM furnace_batches WHERE code=%s"
    if lock:
        query += " FOR UPDATE"
    batch = conn.execute(query, (code,)).fetchone()
    if not batch:
        raise DomainError(404, "Furnace batch not found")
    return batch


def _water(box):
    return float(box["gross_in_g"] - box["tare_g"]), float(box["gross_out_g"] - box["tare_g"])


def _verify_boxes(conn, material, boxes):
    seen = set()
    for box in boxes:
        if box.box in seen:
            raise DomainError(409, f"Box {box.box} appears twice in this furnace batch")
        seen.add(box.box)
        part = tray(conn, box.box)
        if part["material"] != material:
            raise DomainError(409, "Furnace batch material does not match the recorded liner")
        if box.gross_out_g < box.tare_g:
            raise DomainError(409, "Leaving gross mass cannot be below the recorded tare")
        if box.gross_in_g <= box.gross_out_g:
            raise DomainError(409, "Entering gross mass cannot be below the leaving gross mass")


def _curves(conn, batch):
    return conn.execute(
        """
        SELECT c.*, e.head_total_g, e.tail_total_g, e.tail_peak_total_g, e.removed_total_g
        FROM furnace_curves c JOIN furnace_curve_estimates e ON e.curve=c.id
        WHERE c.batch=%s ORDER BY c.id
        """, (batch,),
    ).fetchall()


def _boxes(conn, batch):
    return conn.execute("SELECT * FROM furnace_boxes WHERE batch=%s ORDER BY box", (batch,)).fetchall()


def _claims(conn, batch):
    return conn.execute(
        "SELECT * FROM furnace_claims WHERE batch=%s ORDER BY id", (batch,),
    ).fetchall()


def _pair(curves, boxes):
    """Return {(curve, box): distance} for every unclaimed curve/box pair."""
    pairs = {}
    for curve in curves:
        head, tail = float(curve["head_total_g"]), float(curve["tail_total_g"])
        for box in boxes:
            initial, final = _water(box)
            pairs[(curve["id"], box["box"])] = abs(head - initial) + abs(tail - final)
    return pairs


def recompute(conn, code):
    """Rewrite recommendations for every unclaimed curve against unclaimed boxes."""
    claims = _claims(conn, code)
    claimed_curves = {row["curve"] for row in claims}
    claimed_boxes = {row["box"] for row in claims}
    curves = [row for row in _curves(conn, code) if row["id"] not in claimed_curves]
    boxes = [row for row in _boxes(conn, code) if row["box"] not in claimed_boxes]
    pairs = _pair(curves, boxes)

    nearest = {
        curve["id"]: sorted((pairs[(curve["id"], box["box"])], box["box"]) for box in boxes)
        for curve in curves
    }
    ambiguous = set()
    for curve_id, candidates in nearest.items():
        if len(candidates) < 2:
            continue
        closest, runner_up = candidates[:2]
        if closest[0] <= MATCH_TOLERANCE_G and runner_up[0] - closest[0] < AMBIGUITY_MARGIN_G:
            ambiguous.add(curve_id)
    # Two near-identical curves both preferring the same box cannot both take it.
    for box in boxes:
        contenders = sorted((pairs[(curve["id"], box["box"])], curve["id"])
                            for curve in curves if nearest[curve["id"]] and nearest[curve["id"]][0][1] == box["box"])
        if len(contenders) > 1 and contenders[1][0] - contenders[0][0] < AMBIGUITY_MARGIN_G:
            ambiguous.update(curve_id for _, curve_id in contenders)
    ambiguous = {curve_id for curve_id in ambiguous if curve_id not in claimed_curves}

    candidates = sorted(
        (nearest[curve["id"]][0][0], curve["id"]) for curve in curves
        if curve["id"] not in ambiguous and nearest[curve["id"]]
        and nearest[curve["id"]][0][0] <= MATCH_TOLERANCE_G
    )

    assigned_curves, assigned_boxes, pairings = set(), set(), []
    for distance, curve_id in candidates:
        if curve_id in assigned_curves:
            continue
        free = sorted((pairs[(curve_id, box["box"])], box["box"]) for box in boxes
                      if box["box"] not in assigned_boxes)
        for value, box_code in free:
            if value > MATCH_TOLERANCE_G:
                break
            assigned_curves.add(curve_id)
            assigned_boxes.add(box_code)
            pairings.append((curve_id, box_code, value, None))
            break

    for curve in curves:
        if curve["id"] in assigned_curves:
            continue
        if curve["id"] in ambiguous:
            reason = BLANK_AMBIGUOUS
        elif not boxes:
            reason = BLANK_NO_FREE_BOX
        elif all(pairs[(curve["id"], box["box"])] > MATCH_TOLERANCE_G for box in boxes):
            reason = BLANK_TOO_FAR
        else:
            reason = BLANK_NO_FREE_BOX
        pairings.append((curve["id"], None, None, reason))

    conn.execute("DELETE FROM furnace_pairings WHERE batch=%s", (code,))
    with conn.cursor() as cursor:
        cursor.executemany(
            """
            INSERT INTO furnace_pairings(batch,curve,recommended_box,blank_reason,distance_g)
            VALUES (%s,%s,%s,%s,%s)
            """, [(code, curve_id, box, reason, None if value is None else round(value, 3))
                  for curve_id, box, value, reason in pairings],
        )
    return pairings


def recent(conn, limit=50):
    return {"batches": conn.execute(
        "SELECT * FROM furnace_batches ORDER BY created_at DESC LIMIT %s", (limit,),
    ).fetchall()}


def register(conn, body, actor):
    if conn.execute("SELECT 1 FROM furnace_batches WHERE code=%s", (body.code,)).fetchone():
        raise DomainError(409, "Furnace batch already exists")
    _verify_boxes(conn, body.material, body.boxes)
    reference = traces(conn, body.material)
    conn.execute(
        """
        INSERT INTO furnace_batches(code,material,station_ref,opened_by)
        VALUES (%s,%s,%s,%s)
        """, (body.code, body.material, body.station_ref, actor),
    )
    with conn.cursor() as cursor:
        cursor.executemany(
            """
            INSERT INTO furnace_boxes(batch,box,tare_g,gross_in_g,gross_out_g)
            VALUES (%s,%s,%s,%s,%s)
            """, [(body.code, box.box, box.tare_g, box.gross_in_g, box.gross_out_g)
                  for box in body.boxes],
        )
    for curve in body.curves:
        estimate = total_residual_curve(reference, [sample.model_dump() for sample in curve.samples])
        inserted = conn.execute(
            "INSERT INTO furnace_curves(batch,export_ref,sensor_material) VALUES (%s,%s,%s) RETURNING *",
            (body.code, curve.export_ref, body.material),
        ).fetchone()
        with conn.cursor() as cursor:
            cursor.executemany(
                """
                INSERT INTO furnace_curve_signals(curve,ordinal,surface_signal,depth_signal,air_signal)
                VALUES (%s,%s,%s,%s,%s)
                """, [(inserted["id"], idx, sample.surface_signal, sample.depth_signal, sample.air_signal)
                      for idx, sample in enumerate(curve.samples)],
            )
        conn.execute(
            """
            INSERT INTO furnace_curve_estimates(curve,head_total_g,tail_total_g,tail_peak_total_g,
                removed_total_g,method,reference_sha256)
            VALUES (%s,%s,%s,%s,%s,%s,%s)
            """, (inserted["id"], round(estimate["head_total_g"], 5), round(estimate["tail_total_g"], 5),
                  round(estimate["tail_peak_total_g"], 5), round(estimate["removed_total_g"], 5),
                  estimate["method"], estimate["reference_sha256"]),
        )
    recompute(conn, body.code)
    return detail(conn, body.code)


def detail(conn, code):
    batch = _batch(conn, code)
    boxes = _boxes(conn, code)
    for box in boxes:
        box["initial_water_g"], box["final_water_g"] = _water(box)
    return {"batch": batch, "boxes": boxes, "curves": _curves(conn, code),
            "pairings": conn.execute(
                "SELECT * FROM furnace_pairings WHERE batch=%s ORDER BY curve", (code,),
            ).fetchall(), "claims": _claims(conn, code)}


def claim(conn, code, body, actor):
    _batch(conn, code, lock=True)
    curve = conn.execute(
        """
        SELECT c.*, e.tail_total_g, e.tail_peak_total_g FROM furnace_curves c
        JOIN furnace_curve_estimates e ON e.curve=c.id WHERE c.id=%s AND c.batch=%s
        """, (body.curve, code),
    ).fetchone()
    if not curve:
        raise DomainError(404, "Curve does not belong to this furnace batch")
    if conn.execute("SELECT 1 FROM furnace_claims WHERE batch=%s AND curve=%s", (code, body.curve)).fetchone():
        raise DomainError(409, "This curve has already been claimed")
    if not conn.execute("SELECT 1 FROM furnace_boxes WHERE batch=%s AND box=%s", (code, body.box)).fetchone():
        raise DomainError(404, "Box does not belong to this furnace batch")
    if conn.execute("SELECT 1 FROM furnace_claims WHERE batch=%s AND box=%s", (code, body.box)).fetchone():
        raise DomainError(409, "This box has already been claimed")
    tail = float(curve["tail_total_g"])
    peak = float(curve["tail_peak_total_g"])
    final_water = _water(conn.execute(
        "SELECT * FROM furnace_boxes WHERE batch=%s AND box=%s", (code, body.box),
    ).fetchone())[1]
    decision = "dry" if peak <= DRY_TAIL_TOTAL_G else "hold"
    if decision == "dry" and final_water > DRY_BOX_WATER_G:
        # A curve that dry-clears but the claimed box still weighs wetter than the
        # reweigh clearance cannot both be trusted; keep the box held for review.
        decision = "hold"
    pairing = conn.execute(
        "SELECT recommended_box, distance_g FROM furnace_pairings WHERE batch=%s AND curve=%s",
        (code, body.curve),
    ).fetchone()
    result = conn.execute(
        """
        INSERT INTO furnace_claims(batch,curve,box,decision,tail_total_g,box_final_water_g,
            recommended_box,distance_g,claimed_by)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *
        """, (code, body.curve, body.box, decision, round(tail, 5), round(final_water, 5),
              pairing["recommended_box"], pairing["distance_g"], actor),
    ).fetchone()
    recompute(conn, code)
    return result
