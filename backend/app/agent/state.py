"""Agent execution state — maintained across a single agent run."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Optional
from datetime import datetime


@dataclass
class StepObservation:
    tool_name: str
    arguments: dict
    result: Any
    success: bool
    error: Optional[str]
    execution_time_ms: int
    sequence: int


@dataclass
class AgentState:
    """Complete state for one agent run."""
    run_id: str
    workspace_id: str
    conversation_id: str
    user_prompt: str
    dataset_id: Optional[str] = None
    db_connection_id: Optional[str] = None

    # Execution tracking
    iterations: int = 0
    tool_call_count: int = 0
    observations: list[StepObservation] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    # Plan + result
    plan: Optional[dict] = None
    final_response: Optional[str] = None
    artifacts: list[dict] = field(default_factory=list)

    # Conversation history for the LLM
    llm_messages: list[dict] = field(default_factory=list)

    # Status flags
    is_complete: bool = False
    requires_confirmation: bool = False
    confirmation_prompt: Optional[str] = None

    started_at: datetime = field(default_factory=datetime.utcnow)

    def add_observation(self, obs: StepObservation) -> None:
        self.observations.append(obs)
        self.tool_call_count += 1

    def add_artifact(self, artifact: dict) -> None:
        self.artifacts.append(artifact)

    def add_error(self, error: str) -> None:
        self.errors.append(error)

    def get_observations_summary(self) -> list[dict]:
        """Return a compact summary of observations for LLM context."""
        return [
            {
                "tool": o.tool_name,
                "success": o.success,
                "result": o.result if o.success else None,
                "error": o.error if not o.success else None,
                "sequence": o.sequence,
            }
            for o in self.observations
        ]
