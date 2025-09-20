from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Protocol


class LLMProvider(Protocol):
    def generate(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.2,
        max_tokens: int = 800,
    ) -> str:
        ...


@dataclass
class OpenAIConfig:
    model: str = "gpt-4o-mini"
    temperature: float = 0.2
    max_tokens: int = 800


class OpenAIProvider:
    """Thin wrapper around OpenAI Chat Completions API.

    Requires `openai` package and `OPENAI_API_KEY` in the environment.
    """

    def __init__(self, config: Optional[OpenAIConfig] = None) -> None:
        self.config = config or OpenAIConfig()
        try:
            from openai import OpenAI  # type: ignore
        except Exception as e:
            raise RuntimeError(
                "The 'openai' package is required for OpenAIProvider. Install with: pip install openai"
            ) from e
        # Defer client creation until first call to allow dotenv usage by caller
        self._client = None

    def _get_client(self):
        if self._client is None:
            from openai import OpenAI  # type: ignore
            self._client = OpenAI()
        return self._client

    def generate(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.2,
        max_tokens: int = 800,
    ) -> str:
        client = self._get_client()
        resp = client.chat.completions.create(
            model=model or self.config.model,
            messages=messages,
            temperature=temperature if temperature is not None else self.config.temperature,
            max_tokens=max_tokens if max_tokens is not None else self.config.max_tokens,
        )
        content = resp.choices[0].message.content if resp.choices else ""
        return content or ""


@dataclass
class OllamaConfig:
    model: str = "llama3.1:8b"
    host: Optional[str] = None  # e.g. "http://localhost:11434"


class OllamaProvider:
    """Thin wrapper around the local Ollama server chat API.

    Requires `ollama` package and a running Ollama server. Configure host with OLLAMA_HOST
    or via config.host.
    """

    def __init__(self, config: Optional[OllamaConfig] = None) -> None:
        self.config = config or OllamaConfig()
        try:
            import ollama  # type: ignore
        except Exception as e:
            raise RuntimeError(
                "The 'ollama' package is required for OllamaProvider. Install with: pip install ollama"
            ) from e
        self._client = None

    def _get_client(self):
        import ollama  # type: ignore
        if self._client is None:
            if self.config.host:
                self._client = ollama.Client(host=self.config.host)
            else:
                self._client = ollama.Client()
        return self._client

    def generate(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.2,
        max_tokens: int = 800,
    ) -> str:
        client = self._get_client()
        # Map to Ollama options
        options = {"temperature": float(temperature) if temperature is not None else 0.2}
        if max_tokens is not None:
            options["num_predict"] = int(max_tokens)
        resp = client.chat(
            model=model or self.config.model,
            messages=messages,
            options=options,
        )
        # resp: { 'message': {'content': '...'} , ... }
        try:
            return (resp.get("message") or {}).get("content") or ""
        except Exception:
            return ""


