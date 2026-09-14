"""
LLM Provider Abstraction — supports Gemini models via official OpenAI compatibility interface.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
import httpx
from dotenv import load_dotenv

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

load_dotenv(override=True)


@dataclass
class LLMMessage:
    role: str
    content: Any  # Can be str, list, or dict
    name: Optional[str] = None
    tool_call_id: Optional[str] = None
    tool_calls: Optional[List[Dict[str, Any]]] = None
    extra: Optional[Dict[str, Any]] = field(default_factory=dict)


@dataclass
class LLMResponse:
    content: str = ""
    tool_calls: List[Dict[str, Any]] = field(default_factory=list)
    raw_message: Any = None
    raw_response: Any = None

    @property
    def has_tool_calls(self) -> bool:
        return len(self.tool_calls) > 0


def _sanitize_schema(schema: dict) -> dict:
    """Recursively strips JSON Schema keys unsupported by Google Gemini."""
    if not isinstance(schema, dict):
        return schema

    cleaned = schema.copy()
    cleaned.pop("$schema", None)
    cleaned.pop("additionalProperties", None)

    if "properties" in cleaned and isinstance(cleaned["properties"], dict):
        cleaned["properties"] = {
            k: _sanitize_schema(v) for k, v in cleaned["properties"].items()
        }

    if "items" in cleaned and isinstance(cleaned["items"], dict):
        cleaned["items"] = _sanitize_schema(cleaned["items"])

    return cleaned


class LLMProvider:
    async def generate(
        self,
        messages: List[LLMMessage],
        tools: Optional[List[Dict[str, Any]]] = None,
        system: Optional[str] = None,
        max_tokens: int = 4096,
        temperature: float = 0.2,
    ) -> LLMResponse:
        raise NotImplementedError


class OpenAIProvider(LLMProvider):
    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        self.api_key = (
            api_key
            or os.getenv("GEMINI_API_KEY")
            or getattr(getattr(settings, "llm", None), "openai_api_key", None)
            or os.getenv("OPENAI_API_KEY")
        )

        if not self.api_key:
            raise ValueError("API key missing. Set GEMINI_API_KEY or OPENAI_API_KEY.")

        self.model = model or os.getenv("LLM_DEFAULT_MODEL", "gemini-2.5-flash")
        self.base_url = "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"

    async def generate(
        self,
        messages: List[LLMMessage],
        tools: Optional[List[Dict[str, Any]]] = None,
        system: Optional[str] = None,
        max_tokens: int = 4096,
        temperature: float = 0.2,
    ) -> LLMResponse:
        formatted_messages = []

        if system:
            formatted_messages.append({"role": "system", "content": system})

        for msg in messages:
            if isinstance(msg, dict):
                role = msg.get("role", "")
                content = msg.get("content")
                name = msg.get("name")
                tool_call_id = msg.get("tool_call_id")
                tool_calls = msg.get("tool_calls")
                extra = msg.get("extra", {})
            else:
                role = getattr(msg, "role", "")
                content = getattr(msg, "content", None)
                name = getattr(msg, "name", None)
                tool_call_id = getattr(msg, "tool_call_id", None)
                tool_calls = getattr(msg, "tool_calls", None)
                extra = getattr(msg, "extra", {}) or {}

            if role == "tool":
                formatted_messages.append({
                    "role": "tool",
                    "name": name or "execute_readonly_sql",
                    "tool_call_id": tool_call_id or "call_default",
                    "content": json.dumps(content) if isinstance(content, (dict, list)) else str(content or ""),
                })
            elif role == "assistant":
                asst_dict: Dict[str, Any] = {"role": "assistant"}
                if content is not None:
                    asst_dict["content"] = str(content)

                if tool_calls:
                    enriched_calls = []
                    for tc in tool_calls:
                        if isinstance(tc, dict):
                            call_id = tc.get("id") or "call_default"
                            fn_name = tc.get("function", {}).get("name") if isinstance(tc.get("function"), dict) else tc.get("name", "tool")
                            fn_args = tc.get("function", {}).get("arguments") if isinstance(tc.get("function"), dict) else tc.get("arguments", {})
                            thought_sig = tc.get("thought_signature") or "skip_thought_signature_validator"
                        else:
                            call_id = getattr(tc, "id", "call_default")
                            fn_name = tc.function.name
                            fn_args = tc.function.arguments
                            thought_sig = getattr(tc, "thought_signature", "skip_thought_signature_validator")

                        if isinstance(fn_args, dict):
                            fn_args = json.dumps(fn_args)

                        enriched_call = {
                            "id": call_id,
                            "type": "function",
                            "function": {
                                "name": fn_name,
                                "arguments": fn_args,
                            },
                            "thought_signature": thought_sig,
                            "extra_content": {
                                "google": {
                                    "thought_signature": thought_sig
                                }
                            }
                        }
                        enriched_calls.append(enriched_call)

                    asst_dict["tool_calls"] = enriched_calls

                if isinstance(extra, dict):
                    asst_dict.update(extra)

                formatted_messages.append(asst_dict)
            else:
                formatted_messages.append({
                    "role": role,
                    "content": str(content) if content and not isinstance(content, (str, list)) else (content or ""),
                })

        formatted_tools = None
        if tools:
            formatted_tools = []
            for t in tools:
                if "type" in t and t["type"] == "function":
                    func_data = t["function"].copy()
                    func_data["parameters"] = _sanitize_schema(func_data.get("parameters", {}))
                    formatted_tools.append({"type": "function", "function": func_data})
                else:
                    params = t.get("input_schema", t.get("parameters", {}))
                    formatted_tools.append({
                        "type": "function",
                        "function": {
                            "name": t.get("name"),
                            "description": t.get("description", ""),
                            "parameters": _sanitize_schema(params),
                        },
                    })

        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": formatted_messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }

        if formatted_tools:
            payload["tools"] = formatted_tools

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        try:
            async with httpx.AsyncClient(timeout=60.0) as http_client:
                response = await http_client.post(self.base_url, headers=headers, json=payload)
                response.raise_for_status()
                res_json = response.json()

            choice = res_json["choices"][0]
            msg_data = choice["message"]

            parsed_tool_calls = []
            raw_tool_calls = msg_data.get("tool_calls", [])
            for tc in raw_tool_calls:
                fn_info = tc.get("function", {})
                raw_args = fn_info.get("arguments", "")
                try:
                    args = json.loads(raw_args) if isinstance(raw_args, str) and raw_args else (raw_args if isinstance(raw_args, dict) else {})
                except json.JSONDecodeError:
                    args = {}

                thought_sig = (
                    tc.get("thought_signature")
                    or tc.get("extra_content", {}).get("google", {}).get("thought_signature")
                    or "skip_thought_signature_validator"
                )

                parsed_tool_calls.append({
                    "id": tc.get("id", "call_default"),
                    "name": fn_info.get("name", ""),
                    "arguments": args,
                    "thought_signature": thought_sig,
                })

            return LLMResponse(
                content=msg_data.get("content") or "",
                tool_calls=parsed_tool_calls,
                raw_message=msg_data,
                raw_response=res_json,
            )

        except httpx.HTTPStatusError as e:
            logger.error("openai_generation_error", error=e.response.text)
            raise e
        except Exception as e:
            logger.error("openai_generation_error", error=str(e))
            raise e


def get_llm_provider() -> LLMProvider:
    return OpenAIProvider()