"""Dispatch independent component analysis for toolbox liners."""
from core.errors import DomainError
from domain.separation_jobs import model


def run(conn, kind, payload):
    if kind != "separate_tray_moisture":
        raise DomainError(422, "Unknown lining drier task")
    return model(conn, payload["run"])
