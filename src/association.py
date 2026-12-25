from pydantic import BaseModel, ConfigDict, Field, AwareDatetime, model_validator
from typing import Literal, Optional, Annotated
from paths33 import cfg, ROOT, read, save

ID = Annotated[str, Field(min_length=1, max_length=128)]
Unit = Annotated[float, Field(ge=0, le=1)]


class Base(BaseModel):
    model_config = ConfigDict(
        extra="forbid", allow_inf_nan=False, str_strip_whitespace=True
    )


class Identity(Base):
    inspection_id: ID = Field(pattern=r"^[A-Za-z0-9_-]+$")
    product_id: ID
    batch_id: ID
    timestamp: AwareDatetime


class Source(Identity):
    result_id: ID
    model_version: ID
    source: ID


class Signal(Source):
    score: Unit
    threshold: Unit
    confidence: Optional[Unit]
    manual_review: bool = False
    reasons: list[str] = []

    @model_validator(mode="after")
    def consistent(self):
        if (self.status != "OK" and self.status != "NORMAL") != (
            self.score >= self.threshold
        ):
            raise ValueError("状态和阈值不一致")
        return self


class Visual(Signal):
    status: Literal["OK", "NG"]


class Audio(Signal):
    status: Literal["NORMAL", "ABNORMAL"]


class Measure(Source):
    measured_mm: float = Field(ge=0)
    tolerance_min_mm: float
    tolerance_max_mm: float

    @model_validator(mode="after")
    def check(self):
        if self.tolerance_min_mm > self.tolerance_max_mm:
            raise ValueError("公差带错误")
        return self


class Event(Identity):
    schema_version: Literal["1.0"]
    pairing_type: Literal["real", "synthetic"]
    pair_version: ID
    visual: Optional[Visual] = None
    audio: Optional[Audio] = None
    measurement: Optional[Measure] = None
    evidence_id: Optional[ID] = None


def associate(e, registry=None):
    parts = [x for x in (e.visual, e.audio, e.measurement) if x]
    for x in parts:
        for k in ["product_id", "batch_id", "inspection_id"]:
            if getattr(x, k) != getattr(e, k):
                raise ValueError("MISMATCH_" + k)
    times = [x.timestamp for x in parts + [e]]
    if (max(times) - min(times)).total_seconds() > cfg["sync_seconds"]:
        raise ValueError("TIME_SKEW")
    if len({x.result_id for x in parts}) != len(parts):
        raise ValueError("DUPLICATE_RESULT_ID")
    if e.pairing_type == "real":
        if registry is None:
            registry = read(ROOT / "datasets/real_pairs/manifest.json")
        if (
            not e.evidence_id
            or not e.visual
            or not e.audio
            or e.model_dump(mode="json") not in registry
        ):
            raise ValueError("UNVERIFIED_REAL")
    return e


if __name__ == "__main__":
    save("schemas/input-1.0.json", Event.model_json_schema())
