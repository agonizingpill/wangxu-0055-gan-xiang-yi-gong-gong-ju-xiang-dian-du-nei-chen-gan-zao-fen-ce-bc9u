"""Keep each drier packet with its measured material identity and ordinal evidence."""
from core.errors import DomainError
from domain.drying_register import editable
from domain.tray_inventory import tray

SIGNALS = ("surface_signal", "depth_signal", "air_signal")


def attach(conn, code, data):
    docket = editable(conn, code)
    part = tray(conn, docket["tray"])
    if data.sensor_material != part["material"]:
        raise DomainError(409, "Sensor packet was calibrated for a different liner material")
    result = conn.execute(
        "INSERT INTO lining_sensor_packets(run,sensor_material,export_ref) VALUES (%s,%s,%s) RETURNING *",
        (code, data.sensor_material, data.export_ref),
    ).fetchone()
    with conn.cursor() as cursor:
        cursor.executemany(
            "INSERT INTO lining_signals(packet,ordinal,surface_signal,depth_signal,air_signal) VALUES (%s,%s,%s,%s,%s)",
            [(result['id'], idx, p.surface_signal, p.depth_signal, p.air_signal) for idx, p in enumerate(data.samples)],
        )
    return result


def latest(conn, code):
    return conn.execute("SELECT * FROM lining_sensor_packets WHERE run=%s ORDER BY id DESC LIMIT 1", (code,)).fetchone()


def readings(conn, packet):
    return conn.execute(
        "SELECT * FROM lining_signals WHERE packet=%s ORDER BY ordinal", (packet,),
    ).fetchall()
