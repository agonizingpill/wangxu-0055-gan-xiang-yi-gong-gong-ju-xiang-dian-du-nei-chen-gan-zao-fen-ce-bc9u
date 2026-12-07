"""Retain two-mass stability slips realistic to the tray's physical dry tare."""
from decimal import Decimal

from core.errors import DomainError
from domain.contracts import WeighResult
from domain.drying_register import editable
from domain.sensor_packets import latest as latest_packet
from domain.tray_inventory import tray


def capture(conn, code, slip, actor):
    run = editable(conn, code)
    packet = latest_packet(conn, code)
    if packet is None:
        raise DomainError(409, "Import a drying packet before recording final physical mass")
    part = tray(conn, run["tray"])
    weights = [Decimal(str(slip.gross_first_g)), Decimal(str(slip.gross_second_g))]
    if min(weights) < part["dry_tare_g"] - Decimal(".3") or max(weights) > run["wet_start_g"]:
        raise DomainError(409, "Reweigh falls outside dry-tare and wet-entry mass bounds")
    clearance = (
        max(weights) - part["dry_tare_g"] <= Decimal("1.5")
        and abs(weights[0] - weights[1]) <= Decimal(".3")
    )
    result = WeighResult.ACCEPTED if clearance else WeighResult.REPEAT
    return conn.execute(
        """
        INSERT INTO tray_reweighs(run,packet,slip_ref,balance_ref,gross_first_g,gross_second_g,result,weighed_by)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *
        """, (code, packet["id"], slip.slip_ref, slip.balance_ref, *weights, result, actor),
    ).fetchone()


def latest(conn, code):
    return conn.execute("SELECT * FROM tray_reweighs WHERE run=%s ORDER BY id DESC LIMIT 1", (code,)).fetchone()
