"""
Core agent implementation — implements the agentic loop:
  User → LLM → tool selection → execution → observation → LLM → ... → final response
"""
from __future__ import annotations

import asyncio
import json
import time
import uuid
from typing import Any, AsyncIterator, Optional

from app.agent.llm_provider import LLMMessage, LLMProvider, LLMResponse, get_llm_provider
from app.agent.prompts.system import AGENT_SYSTEM_PROMPT
from app.agent.state import AgentState, StepObservation
from app.agent.tool_registry import tool_registry
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

MAX_ITERATIONS = settings.agent.max_iterations
MAX_TOOL_CALLS = settings.agent.max_tool_calls


class AgentExecutor:
    """
    Orchestrates the agentic loop for a single user request.
    Streams events for real-time frontend updates.
    """

    def __init__(self, llm_provider: Optional[LLMProvider] = None):
        self._llm = llm_provider or get_llm_provider()

    def _to_llm_messages(self, messages_list: list[dict]) -> list[LLMMessage]:
        """Convert raw dict state messages to LLMMessage objects preserving all metadata."""
        formatted = []
        for m in messages_list:
            formatted.append(
                LLMMessage(
                    role=m.get("role", ""),
                    content=m.get("content"),
                    name=m.get("name"),
                    tool_call_id=m.get("tool_call_id"),
                    tool_calls=m.get("tool_calls"),
                    extra=m.get("extra", {}),
                )
            )
        return formatted

    async def run(
        self,
        state: AgentState,
        dataset_context: Optional[dict] = None,
    ) -> AgentState:
        system_prompt = self._build_system_prompt(state, dataset_context)
        state.llm_messages = [{"role": "user", "content": state.user_prompt}]
        start_time = time.monotonic()

        while not state.is_complete:
            state.iterations += 1

            if state.iterations > MAX_ITERATIONS:
                state.add_error("Max iterations reached")
                state.final_response = (
                    "I've reached the maximum number of reasoning steps. "
                    "Here is what I found so far:\n\n" + self._summarize_observations(state)
                )
                state.is_complete = True
                break

            if state.tool_call_count >= MAX_TOOL_CALLS:
                state.add_error("Max tool calls reached")
                state.is_complete = True
                break

            llm_messages = self._to_llm_messages(state.llm_messages)

            try:
                response = await self._llm.generate(
                    messages=llm_messages,
                    tools=tool_registry.all_definitions(),
                    system=system_prompt,
                    max_tokens=settings.llm.max_tokens,
                    temperature=settings.llm.temperature,
                )
            except Exception as e:
                logger.error("llm_generation_failed", error=str(e))
                state.add_error(f"LLM error: {str(e)}")
                state.final_response = f"I encountered an error while processing your request: {str(e)}"
                state.is_complete = True
                break

            if response.has_tool_calls:
                processed_tool_calls = []
                for tc in response.tool_calls:
                    tc_id = tc.get("id") or f"call_{uuid.uuid4().hex[:8]}"
                    processed_tool_calls.append({
                        "id": tc_id,
                        "name": tc["name"],
                        "arguments": tc.get("arguments", {}),
                    })

                assistant_msg = self._build_assistant_content(response, processed_tool_calls)
                state.llm_messages.append(assistant_msg)

                for tc in processed_tool_calls:
                    tool_name = tc["name"]
                    arguments = tc["arguments"]
                    tool_id = tc["id"]

                    logger.info("executing_tool", tool=tool_name, args=arguments)

                    tool_def = tool_registry.get(tool_name)
                    if tool_def:
                        props = tool_def.input_schema.get("properties", {})
                        if "dataset_id" in props and "dataset_id" not in arguments and state.dataset_id:
                            arguments["dataset_id"] = state.dataset_id

                    t_start = time.monotonic()
                    tool_result = await tool_registry.execute(tool_name, arguments)
                    elapsed_ms = int((time.monotonic() - t_start) * 1000)

                    obs = StepObservation(
                        tool_name=tool_name,
                        arguments=arguments,
                        result=tool_result.result if tool_result.success else None,
                        success=tool_result.success,
                        error=tool_result.error,
                        execution_time_ms=elapsed_ms,
                        sequence=state.tool_call_count,
                    )
                    state.add_observation(obs)

                    if tool_result.success and tool_result.result:
                        r = tool_result.result
                        if isinstance(r, dict) and r.get("artifact_type") in ("chart", "table", "csv"):
                            state.add_artifact(r)

                    result_text = json.dumps(tool_result.result) if tool_result.success else f"ERROR: {tool_result.error}"
                    state.llm_messages.append({
                        "role": "tool",
                        "tool_call_id": tool_id,
                        "name": tool_name,
                        "content": result_text,
                    })

            else:
                if response.content and response.content.strip():
                    state.final_response = response.content.strip()
                else:
                    state.final_response = "Analysis complete. " + self._summarize_observations(state)
                state.is_complete = True

        elapsed_total = int((time.monotonic() - start_time) * 1000)
        logger.info(
            "agent_run_complete",
            run_id=state.run_id,
            iterations=state.iterations,
            tool_calls=state.tool_call_count,
            elapsed_ms=elapsed_total,
        )
        return state

    async def run_streaming(
        self,
        state: AgentState,
        dataset_context: Optional[dict] = None,
    ) -> AsyncIterator[dict]:
        system_prompt = self._build_system_prompt(state, dataset_context)
        state.llm_messages = [{"role": "user", "content": state.user_prompt}]

        yield {"event": "thinking", "data": {"message": "Analyzing your request..."}}

        while not state.is_complete:
            state.iterations += 1

            if state.iterations > MAX_ITERATIONS or state.tool_call_count >= MAX_TOOL_CALLS:
                state.final_response = self._summarize_observations(state)
                state.is_complete = True
                break

            llm_messages = self._to_llm_messages(state.llm_messages)

            try:
                response = await self._llm.generate(
                    messages=llm_messages,
                    tools=tool_registry.all_definitions(),
                    system=system_prompt,
                    max_tokens=settings.llm.max_tokens,
                )
            except Exception as e:
                yield {"event": "error", "data": {"message": str(e)}}
                state.is_complete = True
                break

            if response.has_tool_calls:
                processed_tool_calls = []
                for tc in response.tool_calls:
                    tc_id = tc.get("id") or f"call_{uuid.uuid4().hex[:8]}"
                    processed_tool_calls.append({
                        "id": tc_id,
                        "name": tc["name"],
                        "arguments": tc.get("arguments", {}),
                    })

                assistant_msg = self._build_assistant_content(response, processed_tool_calls)
                state.llm_messages.append(assistant_msg)

                for tc in processed_tool_calls:
                    tool_name = tc["name"]
                    arguments = tc["arguments"]
                    tool_id = tc["id"]

                    yield {"event": "tool_start", "data": {"tool": tool_name, "args": arguments}}
                    tool_def = tool_registry.get(tool_name)
                    if tool_def:
                        props = tool_def.input_schema.get("properties", {})
                        if "dataset_id" in props and "dataset_id" not in arguments and state.dataset_id:
                            arguments["dataset_id"] = state.dataset_id
                    t_start = time.monotonic()
                    tool_result = await tool_registry.execute(tool_name, arguments)
                    elapsed_ms = int((time.monotonic() - t_start) * 1000)

                    obs = StepObservation(
                        tool_name=tool_name,
                        arguments=arguments,
                        result=tool_result.result if tool_result.success else None,
                        success=tool_result.success,
                        error=tool_result.error,
                        execution_time_ms=elapsed_ms,
                        sequence=state.tool_call_count,
                    )
                    state.add_observation(obs)
                    if tool_result.success and tool_result.result:
                        r = tool_result.result
                        if isinstance(r, dict) and r.get("artifact_type") in ("chart", "table", "csv"):
                            state.add_artifact(r)

                    yield {
                        "event": "tool_end",
                        "data": {
                            "tool": tool_name,
                            "success": tool_result.success,
                            "elapsed_ms": elapsed_ms,
                            "result_preview": self._preview_result(tool_result.result) if tool_result.success else None,
                            "error": tool_result.error,
                        },
                    }

                    result_text = json.dumps(tool_result.result) if tool_result.success else f"ERROR: {tool_result.error}"
                    state.llm_messages.append({
                        "role": "tool",
                        "tool_call_id": tool_id,
                        "name": tool_name,
                        "content": result_text,
                    })

            else:
                state.final_response = (response.content.strip() if response.content else None) or self._summarize_observations(state)
                state.is_complete = True

        yield {
            "event": "done",
            "data": {
                "response": state.final_response,
                "artifacts": state.artifacts,
                "tool_calls": state.tool_call_count,
                "iterations": state.iterations,
            },
        }
    def _build_system_prompt(self, state: AgentState, dataset_context: Optional[dict]) -> str:
        """
        Build the system prompt, optionally including dataset context.
        """
        prompt = AGENT_SYSTEM_PROMPT
        if dataset_context:
            prompt += f"\n\n## Active Dataset Context\n```json\n{json.dumps(dataset_context, indent=2)}\n```"
        return prompt

    def _build_assistant_content(self, response: LLMResponse, tool_calls_list: list[dict]) -> dict:
        """Build OpenAI-compatible assistant message block while preserving Gemini metadata."""
        formatted_calls = []
        for tc in tool_calls_list:
            # Extract real signature if present, otherwise fallback to the bypass sentinel
            thought_sig = tc.get("thought_signature") or "skip_thought_signature_validator"

            formatted_call = {
                "id": tc["id"],
                "type": "function",
                "function": {
                    "name": tc["name"],
                    "arguments": json.dumps(tc["arguments"]) if isinstance(tc["arguments"], dict) else tc["arguments"],
                },
                "thought_signature": thought_sig,
                "extra_content": {
                    "google": {
                        "thought_signature": thought_sig
                    }
                }
            }
            formatted_calls.append(formatted_call)

        msg: dict[str, Any] = {
            "role": "assistant",
            "content": response.content or "",
        }

        if formatted_calls:
            msg["tool_calls"] = formatted_calls

        if response.raw_message:
            raw_msg = response.raw_message
            extra = {}
            for field in ("reasoning_content", "thought", "thought_signature"):
                val = getattr(raw_msg, field, None) if not isinstance(raw_msg, dict) else raw_msg.get(field)
                if val:
                    extra[field] = val
            if hasattr(raw_msg, "model_extra") and isinstance(raw_msg.model_extra, dict):
                extra.update(raw_msg.model_extra)
            if extra:
                msg["extra"] = extra

        return msg
    def _summarize_observations(self, state: AgentState) -> str:
        """
        Summarize all tool observations into a human-readable string.
        """
        if not state.observations:
            return "No operations were performed."
        lines = ["Here is a summary of completed operations:\n"]
        for obs in state.observations:
            status = "✓" if obs.success else "✗"
            lines.append(f"{status} {obs.tool_name}")
        return "\n".join(lines)

    def _preview_result(self, result: Any) -> Optional[str]:
        """
        Provide a short preview of tool results for streaming events.
        """
        if not result:
            return None
        if isinstance(result, dict):
            keys = list(result.keys())[:5]
            return f"Keys: {keys}"
        return str(result)[:200]
