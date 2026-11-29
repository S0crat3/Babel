from babel_llm.application.analysis import comparison_pairs
from babel_llm.domain.corpus import Language
from tests.fakes import InMemoryCorpus, make_result


def test_translations_are_paired_with_the_french_original() -> None:
    corpus = InMemoryCorpus({Language.FR: "original", Language.RO: "originalul"})

    [pair] = comparison_pairs(corpus, [make_result(Language.RO, "traduction")])

    assert pair.trial_id == "back-translation:qwen-official:ro:0"
    assert pair.reference == "original"
    assert pair.output == "traduction"


def test_no_outputs_need_no_corpus() -> None:
    assert comparison_pairs(InMemoryCorpus({}), []) == []
