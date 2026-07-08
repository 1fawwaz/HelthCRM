"""
Thin wrapper around the Groq-backed LangChain chat model.

Encapsulates:
  - Primary model (gemma2-9b-it) with automatic fallback to
    llama-3.3-70b-versatile on error/timeout.
  - A JSON-mode helper that asks the model to return strict JSON and
    parses/repairs the response.
"""
import json
import logging
import re
from typing import Any

from langchain_groq import ChatGroq
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage

from app.config import settings

logger = logging.getLogger(__name__)


class LLMUnavailableError(RuntimeError):
    """Raised when both the primary and fallback Groq models fail.

    FastAPI maps this to a structured 503 so the frontend can present a
    friendly 'AI assistant temporarily unavailable' state instead of a
    generic server error.
    """


class LLMClient:
    """Wraps Groq chat models with fallback + JSON extraction helpers."""

    def __init__(self) -> None:
        self._primary: ChatGroq | None = None
        self._fallback: ChatGroq | None = None

    def _get_primary(self) -> ChatGroq:
        if self._primary is None:
            self._primary = ChatGroq(
                api_key=settings.GROQ_API_KEY,
                model=settings.GROQ_PRIMARY_MODEL,
                temperature=settings.LLM_TEMPERATURE,
                max_tokens=settings.LLM_MAX_TOKENS,
            )
        return self._primary

    def _get_fallback(self) -> ChatGroq:
        if self._fallback is None:
            self._fallback = ChatGroq(
                api_key=settings.GROQ_API_KEY,
                model=settings.GROQ_FALLBACK_MODEL,
                temperature=settings.LLM_TEMPERATURE,
                max_tokens=settings.LLM_MAX_TOKENS,
            )
        return self._fallback

    def invoke(self, messages: list[BaseMessage]) -> str:
        """Invoke primary model, transparently falling back on any failure."""
        try:
            response = self._get_primary().invoke(messages)
            return response.content
        except Exception as exc:  # noqa: BLE001 - intentional broad catch for fallback
            logger.warning(
                "Primary model (%s) failed: %s. Falling back to %s.",
                settings.GROQ_PRIMARY_MODEL,
                exc,
                settings.GROQ_FALLBACK_MODEL,
            )
            try:
                response = self._get_fallback().invoke(messages)
                return response.content
            except Exception as fallback_exc:  # noqa: BLE001
                logger.error("Fallback model also failed: %s", fallback_exc)
                raise LLMUnavailableError(
                    "Both the primary and fallback AI models are currently "
                    "unavailable. Check GROQ_API_KEY and network connectivity."
                ) from fallback_exc

    def invoke_json(
        self, system_prompt: str, user_prompt: str
    ) -> dict[str, Any]:
        """
        Invokes the model with instructions to return ONLY JSON, then parses
        the result defensively (models occasionally wrap JSON in markdown
        fences despite instructions).
        """
        messages: list[BaseMessage] = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt),
        ]
        raw = self.invoke(messages)
        return self._parse_json(raw)

    @staticmethod
    def _parse_json(raw: str) -> dict[str, Any]:
        text = raw.strip()
        # Strip markdown code fences if present
        fence_match = re.search(r"```(?:json)?\s*(.*?)\s*```", text, re.DOTALL)
        if fence_match:
            text = fence_match.group(1).strip()

        try:
            return json.loads(text)
        except json.JSONDecodeError:
            # Last resort: grab the first {...} block
            brace_match = re.search(r"\{.*\}", text, re.DOTALL)
            if brace_match:
                try:
                    return json.loads(brace_match.group(0))
                except json.JSONDecodeError:
                    pass
            logger.error("Failed to parse LLM JSON output: %s", raw[:500])
            return {}


llm_client = LLMClient()
