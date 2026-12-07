"""Typed toolbox liner, sensor packet and repeat weighing inputs."""
from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

Code = Annotated[str, Field(min_length=2, max_length=56, pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]+$")]
SignalValue = Annotated[float, Field(ge=-200, le=200)]
Weight = Annotated[float, Field(gt=0, le=10000, multiple_of=.01)]


class Material(StrEnum):
    FELT = "felt"
    FOAM = "foam"


class WeighResult(StrEnum):
    ACCEPTED = "accepted"
    REPEAT = "repeat"


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class TrayInput(Input):
    code: Code
    material: Material
    inner_width_mm: int = Field(ge=50, le=500)
    dry_tare_g: Weight
    storage_ref: Code


class RunInput(Input):
    code: Code
    toolbox: Code
    tray: Code
    station_ref: Code
    wet_start_g: Weight


class Signal(Input):
    surface_signal: SignalValue
    depth_signal: SignalValue
    air_signal: SignalValue


class PacketInput(Input):
    sensor_material: Material
    export_ref: Code
    samples: list[Signal] = Field(min_length=9, max_length=120)


class ReferencePoint(Signal):
    surface_reference_g: float = Field(ge=0, le=50)
    core_reference_g: float = Field(ge=0, le=50)
    ambient_reference: SignalValue


class ReferenceInput(Input):
    code: Code
    material: Material
    export_ref: Code
    samples: list[ReferencePoint] = Field(min_length=12, max_length=200)


class ReweighInput(Input):
    slip_ref: Code
    balance_ref: Code
    gross_first_g: Weight
    gross_second_g: Weight


class RefitInput(Input):
    drying_job: int = Field(gt=0)
    reweigh: int = Field(gt=0)
    latch_ref: Code


class FurnaceBoxInput(Input):
    box: Code
    tare_g: Weight
    gross_in_g: Weight
    gross_out_g: Weight


class FurnaceCurveInput(Input):
    export_ref: Code
    samples: list[Signal] = Field(min_length=9, max_length=120)


class FurnaceBatchInput(Input):
    code: Code
    material: Material
    station_ref: Code
    boxes: list[FurnaceBoxInput] = Field(min_length=1, max_length=40)
    curves: list[FurnaceCurveInput] = Field(min_length=1, max_length=40)


class FurnaceClaimInput(Input):
    curve: int = Field(gt=0)
    box: Code
