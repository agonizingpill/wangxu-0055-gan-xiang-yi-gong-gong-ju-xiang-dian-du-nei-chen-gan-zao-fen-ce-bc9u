"""Manage volunteer box inventory and same-material drier calibration evidence."""
from fastapi import APIRouter, Depends

from core.access import allow
from core.db import transaction
from domain import drying_references, tray_inventory
from domain.contracts import Material, ReferenceInput, TrayInput

router = APIRouter(tags=["工具箱、衬材和参考干燥曲线"])


@router.get("/toolbox-inventory")
def inventory(_actor=Depends(allow())):
    with transaction() as conn:
        return {"boxes": conn.execute("SELECT * FROM volunteer_toolboxes ORDER BY code LIMIT 100").fetchall(),
                "trays": conn.execute("SELECT * FROM lining_trays ORDER BY code LIMIT 100").fetchall()}


@router.post("/lining-trays", status_code=201)
def tray(body: TrayInput, _actor=Depends(allow("admin"))):
    with transaction() as conn:
        return tray_inventory.register(conn, body)


@router.get("/drying-references/{material}")
def refs(material: Material, _actor=Depends(allow())):
    with transaction() as conn:
        return {"runs": conn.execute(
            "SELECT * FROM drying_reference_runs WHERE material=%s ORDER BY code LIMIT 50", (material,),
        ).fetchall()}


@router.post("/drying-references", status_code=201)
def new_reference(body: ReferenceInput, _actor=Depends(allow("admin"))):
    with transaction() as conn:
        return drying_references.add(conn, body)
