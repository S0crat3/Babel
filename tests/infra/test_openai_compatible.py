import json

import httpx
import pytest

from babel_llm.domain.experiment import GenerationParams, Message
from babel_llm.infra.openai_compatible import OpenAICompatibleGenerator
from tests.fakes import make_model

RESPONSE = {
    "model": "qwen2.5:7b-instruct-q8_0",
    "choices": [{"message": {"role": "assistant", "content": "Bonjour."}, "finish_reason": "stop"}],
    "usage": {"prompt_tokens": 12, "completion_tokens": 3},
}


def _generator(
    captured: list[httpx.Request], status: int = 200, api_key: str | None = None
) -> OpenAICompatibleGenerator:
    def handler(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        return httpx.Response(status, json=RESPONSE)

    return OpenAICompatibleGenerator(
        "http://localhost:11434/v1", api_key=api_key, transport=httpx.MockTransport(handler)
    )


def test_sends_controlled_sampling_parameters() -> None:
    captured: list[httpx.Request] = []
    params = GenerationParams(temperature=0.7, top_p=0.95, top_k=40, max_tokens=512, seed=43)

    completion = _generator(captured).generate(
        make_model(), [Message("system", "S"), Message("user", "U")], params
    )

    request = captured[0]
    assert request.url == "http://localhost:11434/v1/chat/completions"
    assert json.loads(request.content) == {
        "model": "qwen2.5:7b-instruct-q8_0",
        "messages": [{"role": "system", "content": "S"}, {"role": "user", "content": "U"}],
        "temperature": 0.7,
        "top_p": 0.95,
        "max_tokens": 512,
        "stream": False,
        "seed": 43,
        "top_k": 40,
    }
    assert completion.text == "Bonjour."
    assert completion.returned_model == "qwen2.5:7b-instruct-q8_0"
    assert completion.finish_reason == "stop"
    assert completion.usage == {"prompt_tokens": 12, "completion_tokens": 3}


def test_omits_unset_seed_and_top_k_and_sends_api_key() -> None:
    captured: list[httpx.Request] = []
    params = GenerationParams(temperature=0.0, top_p=1.0, top_k=None, max_tokens=64, seed=None)

    _generator(captured, api_key="secret").generate(make_model(), [Message("user", "U")], params)

    body = json.loads(captured[0].content)
    assert "seed" not in body
    assert "top_k" not in body
    assert captured[0].headers["Authorization"] == "Bearer secret"


def test_http_errors_are_raised() -> None:
    params = GenerationParams(temperature=0.0, top_p=1.0, top_k=None, max_tokens=64, seed=None)

    with pytest.raises(httpx.HTTPStatusError):
        _generator([], status=404).generate(make_model(), [Message("user", "U")], params)
