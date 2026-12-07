"""Keep isolated test rig traces with separate surface, internal and ambient references."""
from hashlib import sha256
import json


def add(conn, body):
    result = conn.execute(
        "INSERT INTO drying_reference_runs(code,material,export_ref) VALUES (%s,%s,%s) RETURNING *",
        (body.code, body.material, body.export_ref),
    ).fetchone()
    with conn.cursor() as cursor:
        cursor.executemany(
            """
            INSERT INTO drying_reference_signals(run,ordinal,surface_signal,depth_signal,air_signal,
                surface_reference_g,core_reference_g,ambient_reference)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
            """, [(body.code, idx, x.surface_signal, x.depth_signal, x.air_signal, x.surface_reference_g,
                   x.core_reference_g, x.ambient_reference) for idx, x in enumerate(body.samples)],
        )
    return result


def traces(conn, material):
    return conn.execute(
        """
        SELECT s.* FROM drying_reference_signals s JOIN drying_reference_runs r ON r.code=s.run
        WHERE r.material=%s ORDER BY s.run,s.ordinal LIMIT 1500
        """, (material,),
    ).fetchall()


def checksum(rows):
    return sha256(json.dumps(rows, sort_keys=True, default=str).encode()).hexdigest()
