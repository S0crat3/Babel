from dataclasses import dataclass
from enum import StrEnum


class Language(StrEnum):
    FR = "fr"
    EN = "en"
    ES = "es"
    RO = "ro"

    @property
    def english_name(self) -> str:
        return _ENGLISH_NAMES[self]


_ENGLISH_NAMES = {
    Language.FR: "French",
    Language.EN: "English",
    Language.ES: "Spanish",
    Language.RO: "Romanian",
}

# The author writes the original in French, then translates it into the other languages.
ORIGINAL_LANGUAGE = Language.FR


@dataclass(frozen=True)
class SourceText:
    language: Language
    text: str
