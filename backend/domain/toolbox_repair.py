"""Close the work tray only with model clearance, independent reweigh and latch proof."""
from core.errors import DomainError
from domain.contracts import WeighResult
from domain.drying_references import checksum, traces
from domain.drying_register import editable
from domain.reweigh_slips import latest
from domain.sensor_packets import latest as latest_packet
from domain.tray_inventory import tray, verify_fit


def fit(conn, code, proof, actor):
    run = editable(conn, code)
    part = tray(conn, run["tray"], lock=True)
    box = conn.execute("SELECT * FROM volunteer_toolboxes WHERE code=%s", (run["toolbox"],)).fetchone()
    verify_fit(box, part)
    model = conn.execute("SELECT kind,status,result FROM jobs WHERE id=%s", (proof.drying_job,)).fetchone()
    if not model or model["kind"] != "separate_tray_moisture" or model["status"] != "succeeded":
        raise DomainError(409, "A completed moisture separation is required")
    result = model["result"]
    if result["run"] != code or result["material"] != part["material"] or result["decision"] != "dry":
        raise DomainError(409, "Core moisture has not cleared for this exact tray material")
    current = latest_packet(conn, code)
    if current["id"] != result["packet"]:
        raise DomainError(409, "Moisture estimate is stale for the latest drying packet")
    if checksum(traces(conn, part["material"])) != result["reference_sha256"]:
        raise DomainError(409, "Reference run changed after moisture estimate")
    weighed = latest(conn, code)
    if (not weighed or weighed["id"] != proof.reweigh or weighed["packet"] != current["id"]
            or weighed["result"] != WeighResult.ACCEPTED):
        raise DomainError(409, "Current stable physical reweigh is required before refitting")
    if weighed["weighed_by"] == actor:
        raise DomainError(409, "The balance witness and handoff supervisor must be different users")
    return conn.execute(
        """
        INSERT INTO toolbox_refits(run,tray,reweigh,drying_job,latch_ref,issued_by)
        VALUES (%s,%s,%s,%s,%s,%s) RETURNING *
        """, (code, part["code"], weighed["id"], proof.drying_job, proof.latch_ref, actor),
    ).fetchone()


def record(conn, code):
    return conn.execute("SELECT * FROM toolbox_refits WHERE run=%s", (code,)).fetchone()
