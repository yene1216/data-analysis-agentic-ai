"""Central tool registry — register and look up agent tools."""
from __future__ import annotations
import abc
import time
from typing import Any, Callable, Awaitable
from app.core.logging import get_logger
from app.schemas.schemas import ToolDefinition, ToolResult

logger = get_logger(__name__)


class Tool(abc.ABC):
    """Base class for all agent tools."""
    name: str
    description: str
    input_schema: dict

    @abc.abstractmethod
    async def execute(self, **kwargs) -> dict:
        """Execute the tool and return a JSON-serializable result dict."""
        ...

    def get_definition(self) -> ToolDefinition:
        return ToolDefinition(
            name=self.name,
            description=self.description,
            input_schema=self.input_schema,
        )

    def as_llm_tool(self) -> dict:
        """Return in the format the LLM provider expects."""
        return {
            "name": self.name,
            "description": self.description,
            "input_schema": self.input_schema,
        }


class ToolRegistry:
    """Singleton registry for all agent tools."""

    def __init__(self):
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        self._tools[tool.name] = tool
        logger.debug("tool_registered", tool=tool.name)

    def get(self, name: str) -> Tool | None:
        return self._tools.get(name)

    def all_tools(self) -> list[Tool]:
        return list(self._tools.values())

    def all_definitions(self) -> list[dict]:
        return [t.as_llm_tool() for t in self._tools.values()]

    async def execute(self, tool_name: str, arguments: dict) -> ToolResult:
        tool = self.get(tool_name)
        if not tool:
            return ToolResult(
                tool_name=tool_name,
                success=False,
                error=f"Unknown tool: '{tool_name}'. Available tools: {list(self._tools.keys())}",
            )
        start = time.monotonic()
        try:
            result = await tool.execute(**arguments)
            elapsed = int((time.monotonic() - start) * 1000)
            logger.info("tool_executed", tool=tool_name, elapsed_ms=elapsed)
            return ToolResult(tool_name=tool_name, success=True, result=result, execution_time_ms=elapsed)
        except Exception as e:
            elapsed = int((time.monotonic() - start) * 1000)
            logger.error("tool_error", tool=tool_name, error=str(e), elapsed_ms=elapsed)
            return ToolResult(tool_name=tool_name, success=False, error=str(e), execution_time_ms=elapsed)


# Global singleton
tool_registry = ToolRegistry()
