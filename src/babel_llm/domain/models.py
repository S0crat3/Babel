from dataclasses import dataclass
from enum import StrEnum


class Ecosystem(StrEnum):
    """Geographically distinct development ecosystem."""

    CHINA = "china"
    EUROPE = "europe"
    USA = "usa"


class AlignmentCondition(StrEnum):
    OFFICIAL = "official_instruction_tuned"
    UNCENSORED = "uncensored_fine_tuned"


@dataclass(frozen=True)
class ModelSpec:
    """One checkpoint of the design, plus how it is served locally."""

    key: str
    family: str
    ecosystem: Ecosystem
    condition: AlignmentCondition
    hf_id: str
    served_model: str
    quantization: str
    revision: str | None = None
