"""Install River Club toolboxes and independent synthetic three-source rig measurements."""
from random import Random


def mix(surface, core, ambient):
    return (surface + .45 * core + .18 * ambient, .3 * surface + core - .12 * ambient,
            .25 * surface + .25 * core + ambient)


def seed(conn):
    conn.execute(
        """
        INSERT INTO volunteer_toolboxes(code,station,lining_material,tray_width_mm) VALUES
          ('RIVER-BOX-04','河湾义修招募点','felt',176), ('RIVER-BOX-06','河湾图书角修补台','foam',176)
        ON CONFLICT(code) DO NOTHING
        """
    )
    conn.execute(
        """
        INSERT INTO lining_trays(code,material,inner_width_mm,dry_tare_g,storage_ref) VALUES
          ('RIVER-F12','felt',176,92.40,'LINER-CAB-12'),('RIVER-P05','foam',176,88.25,'LINER-CAB-13'),
          ('RIVER-OVER','felt',182,97.35,'LINER-CAB-35')
        ON CONFLICT(code) DO NOTHING
        """
    )
    rng = Random(19550)
    with conn.cursor() as cursor:
        for material in ("felt", "foam"):
            for batch in range(2):
                code = f"REF-{material.upper()}-{batch + 1}"
                cursor.execute(
                    "INSERT INTO drying_reference_runs(code,material,export_ref) VALUES(%s,%s,%s) ON CONFLICT(code) DO NOTHING",
                    (code, material, code + ".csv"),
                )
                points = []
                for idx in range(80):
                    layer = tuple(round(x, 3) for x in (rng.expovariate(.65), rng.expovariate(.80), rng.uniform(-2.7, 2.7)))
                    points.append((code, idx, *(round(value, 3) for value in mix(*layer)), *layer))
                cursor.executemany(
                    """
                    INSERT INTO drying_reference_signals(run,ordinal,surface_signal,depth_signal,air_signal,
                        surface_reference_g,core_reference_g,ambient_reference)
                    VALUES(%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(run,ordinal) DO NOTHING
                    """, points,
                )
