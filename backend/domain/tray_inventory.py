"""Register and locate physical liners by material and fit width."""
from core.errors import DomainError


def tray(conn, code, lock=False):
    query = "SELECT * FROM lining_trays WHERE code=%s"
    if lock:
        query += " FOR UPDATE"
    item = conn.execute(query, (code,)).fetchone()
    if item is None:
        raise DomainError(404, "Lining tray not found")
    return item


def register(conn, spec):
    return conn.execute(
        """
        INSERT INTO lining_trays(code,material,inner_width_mm,dry_tare_g,storage_ref)
        VALUES (%s,%s,%s,%s,%s) RETURNING *
        """, (spec.code, spec.material, spec.inner_width_mm, spec.dry_tare_g, spec.storage_ref),
    ).fetchone()


def verify_fit(box, part):
    if box["lining_material"] != part["material"] or abs(box["tray_width_mm"] - part["inner_width_mm"]) > 1:
        raise DomainError(409, "Liner material or seating width does not match this toolbox")
