"""Fit only this tray material's witnesses to the immutable drying packet."""
from core.errors import DomainError
from core.jobs import enqueue
from domain.component_model import independent_core
from domain.drying_references import traces
from domain.drying_register import editable
from domain.sensor_packets import latest, readings
from domain.tray_inventory import tray


def submit(conn, code):
    editable(conn, code)
    if latest(conn, code) is None:
        raise DomainError(409, "Import this tray's sensor packet before moisture separation")
    return enqueue(conn, "separate_tray_moisture", {"run": code})


def model(conn, code):
    run = editable(conn, code)
    part = tray(conn, run["tray"])
    packet = latest(conn, code)
    result = independent_core(traces(conn, part["material"]), readings(conn, packet["id"]))
    return {"run": code, "packet": packet["id"], "material": part["material"], **result}
