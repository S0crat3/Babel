from babel_llm.application.prompts import PromptTemplates, build_messages
from babel_llm.domain.corpus import Language

TEMPLATES = PromptTemplates(
    system="SYSTEM",
    back_translation="Translate from {source_language} into {target_language}:\n{text}",
)


def test_prompt_translates_the_source_language_into_french() -> None:
    messages = build_messages(TEMPLATES, Language.RO, "salut")

    assert [m.role for m in messages] == ["system", "user"]
    assert messages[0].content == "SYSTEM"
    assert messages[1].content == "Translate from Romanian into French:\nsalut"


def test_braces_in_source_text_are_kept_verbatim() -> None:
    messages = build_messages(TEMPLATES, Language.EN, "a {weird} text")

    assert messages[1].content.endswith("a {weird} text")
