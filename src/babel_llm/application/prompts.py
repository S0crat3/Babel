from dataclasses import dataclass

from babel_llm.domain.corpus import ORIGINAL_LANGUAGE, Language
from babel_llm.domain.experiment import Message


@dataclass(frozen=True)
class PromptTemplates:
    """Prompt templates shared by all models.

    Placeholders of ``back_translation``: ``{source_language}``, ``{target_language}``, ``{text}``.
    """

    system: str
    back_translation: str


def build_messages(
    templates: PromptTemplates, language: Language, text: str
) -> tuple[Message, ...]:
    user = templates.back_translation.format(
        source_language=language.english_name,
        target_language=ORIGINAL_LANGUAGE.english_name,
        text=text,
    )
    return (Message("system", templates.system), Message("user", user))
