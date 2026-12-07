"""Receive an unlabeled same-furnace felt batch and let volunteers claim curves."""
from fastapi import APIRouter, Depends

from core.access import allow
from core.db import transaction
from domain import furnace_pairing
from domain.contracts import FurnaceBatchInput, FurnaceClaimInput

router = APIRouter(tags=["同炉衬盒配对"])


@router.post("/furnace-batches", status_code=201)
def receive(body: FurnaceBatchInput, actor=Depends(allow("operator", "admin"))):
    with transaction() as conn:
        return furnace_pairing.register(conn, body, actor["username"])


@router.get("/furnace-batches")
def recent(_actor=Depends(allow())):
    with transaction() as conn:
        return furnace_pairing.recent(conn)


@router.get("/furnace-batches/{code}")
def detail(code: str, _actor=Depends(allow())):
    with transaction() as conn:
        conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        return furnace_pairing.detail(conn, code)


@router.post("/furnace-batches/{code}/claims", status_code=201)
def claim(code: str, body: FurnaceClaimInput, actor=Depends(allow("operator", "admin"))):
    with transaction() as conn:
        return furnace_pairing.claim(conn, code, body, actor["username"])
