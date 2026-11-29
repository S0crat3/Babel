from collections.abc import Sequence
from typing import Any

import httpx

from babel_llm.domain.experiment import Completion, GenerationParams, Message
from babel_llm.domain.models import ModelSpec


class OpenAICompatibleGenerator:
    """Client for ``POST {base_url}/chat/completions`` (Ollama, LM Studio, vLLM, hosted APIs).

    ``seed`` and ``top_k`` are only sent when set. ``top_k`` is not part of the OpenAI
    spec and servers may ignore either field, so check your server's documentation.
    """

    def __init__(
        self,
        base_url: str,
        api_key: str | None = None,
        timeout: float = 600.0,  # a local 7-8B model at Q8 can take minutes per text
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
        self._base_url = base_url
        self._client = httpx.Client(
            base_url=base_url, headers=headers, timeout=timeout, transport=transport
        )

    @property
    def backend(self) -> str:
        return self._base_url

    def generate(
        self, model: ModelSpec, messages: Sequence[Message], params: GenerationParams
    ) -> Completion:
        payload: dict[str, Any] = {
            "model": model.served_model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "temperature": params.temperature,
            "top_p": params.top_p,
            "max_tokens": params.max_tokens,
            "stream": False,
        }
        if params.seed is not None:
            payload["seed"] = params.seed
        if params.top_k is not None:
            payload["top_k"] = params.top_k

        response = self._client.post("/chat/completions", json=payload)
        response.raise_for_status()
        data = response.json()
        choice = data["choices"][0]
        return Completion(
            text=choice["message"]["content"],
            returned_model=data.get("model"),
            finish_reason=choice.get("finish_reason"),
            usage=data.get("usage") or {},
        )

    def close(self) -> None:
        self._client.close()
