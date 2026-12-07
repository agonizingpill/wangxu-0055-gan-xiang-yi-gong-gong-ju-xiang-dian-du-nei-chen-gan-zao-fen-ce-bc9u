"""Guard a unique open drier circuit for each physical liner tray."""
from core.errors import DomainError
from domain.tray_inventory import tray, verify_fit


def start(conn, spec, actor):
    box = conn.execute("SELECT * FROM volunteer_toolboxes WHERE code=%s FOR UPDATE", (spec.toolbox,)).fetchone()
    if not box:
        raise DomainError(404, "Volunteer toolbox not found")
    part = tray(conn, spec.tray, lock=True)
    verify_fit(box, part)
    if conn.execute("SELECT 1 FROM toolbox_refits WHERE tray=%s", (spec.tray,)).fetchone():
        raise DomainError(409, "This liner was already fitted to a toolbox")
    if conn.execute("SELECT 1 FROM lining_drying_runs WHERE tray=%s", (spec.tray,)).fetchone():
        raise DomainError(409, "A drying docket already exists for this tray")
    active_box = conn.execute(
        """
        SELECT 1 FROM lining_drying_runs d LEFT JOIN toolbox_refits f ON f.run=d.code
        WHERE d.toolbox=%s AND f.run IS NULL LIMIT 1
        """, (spec.toolbox,),
    ).fetchone()
    if active_box:
        raise DomainError(409, "This toolbox already has a pending liner restoration")
    if spec.wet_start_g <= float(part["dry_tare_g"]):
        raise DomainError(409, "Starting tray mass must exceed its documented dry tare")
    return conn.execute(
        """
        INSERT INTO lining_drying_runs(code,toolbox,tray,station_ref,wet_start_g,started_by)
        VALUES (%s,%s,%s,%s,%s,%s) RETURNING *
        """, (spec.code, spec.toolbox, spec.tray, spec.station_ref, spec.wet_start_g, actor),
    ).fetchone()


def get(conn, code, lock=False):
    query = "SELECT * FROM lining_drying_runs WHERE code=%s"
    if lock:
        query += " FOR UPDATE"
    item = conn.execute(query, (code,)).fetchone()
    if not item:
        raise DomainError(404, "Liner drying record not found")
    return item


def editable(conn, code):
    item = get(conn, code, lock=True)
    if conn.execute("SELECT 1 FROM toolbox_refits WHERE run=%s", (code,)).fetchone():
        raise DomainError(409, "Toolbox re-fit already sealed this drying record")
    return item
