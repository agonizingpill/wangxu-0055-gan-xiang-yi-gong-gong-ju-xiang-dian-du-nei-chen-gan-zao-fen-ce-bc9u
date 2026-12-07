"""Collect drying runs, material packets, independent reweigh and fit signatures."""
from fastapi import APIRouter, Depends

from core.access import allow
from core.db import transaction
from domain import drying_register, reweigh_slips, sensor_packets, separation_jobs, toolbox_repair
from domain.contracts import PacketInput, RefitInput, ReweighInput, RunInput

router = APIRouter(tags=["干燥分层和内衬复配"])


@router.post("/lining-runs", status_code=201)
def start(body: RunInput, actor=Depends(allow("operator", "admin"))):
    with transaction() as conn:
        return drying_register.start(conn, body, actor["username"])


@router.get("/lining-runs/{code}")
def run(code: str, _actor=Depends(allow())):
    with transaction() as conn:
        conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        return {"run": drying_register.get(conn, code), "latest_packet": sensor_packets.latest(conn, code),
                "last_reweigh": reweigh_slips.latest(conn, code), "refit": toolbox_repair.record(conn, code)}


@router.post("/lining-runs/{code}/sensor-packets", status_code=201)
def packet(code: str, body: PacketInput, _actor=Depends(allow("operator", "admin"))):
    with transaction() as conn:
        return sensor_packets.attach(conn, code, body)


@router.post("/lining-runs/{code}/separation", status_code=202)
def separate(code: str, _actor=Depends(allow("operator", "admin"))):
    with transaction() as conn:
        return separation_jobs.submit(conn, code)


@router.post("/lining-runs/{code}/reweighs", status_code=201)
def reweigh(code: str, body: ReweighInput, actor=Depends(allow("operator", "admin"))):
    with transaction() as conn:
        return reweigh_slips.capture(conn, code, body, actor["username"])


@router.post("/lining-runs/{code}/refit", status_code=201)
def refit(code: str, body: RefitInput, actor=Depends(allow("admin"))):
    with transaction() as conn:
        return toolbox_repair.fit(conn, code, body, actor["username"])
