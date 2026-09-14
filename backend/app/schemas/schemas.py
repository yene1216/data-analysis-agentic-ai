"""Pydantic schemas for API requests and responses."""
from pydantic import BaseModel, EmailStr, Field, field_validator
from typing import Optional, Any, List, Dict
from datetime import datetime
from enum import Enum


# ─── Auth ────────────────────────────────────────────────────────────────────

class UserCreate(BaseModel):
    email: EmailStr
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=8)
    full_name: Optional[str] = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: str
    email: str
    username: str
    full_name: Optional[str]
    role: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


# ─── Workspace ───────────────────────────────────────────────────────────────

class WorkspaceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: Optional[str] = None


class WorkspaceResponse(BaseModel):
    id: str
    name: str
    description: Optional[str]
    owner_id: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# ─── Dataset ─────────────────────────────────────────────────────────────────

class DatasetResponse(BaseModel):
    id: str
    workspace_id: str
    name: str
    original_filename: Optional[str]
    source_type: str
    status: str
    row_count: Optional[int]
    column_count: Optional[int]
    file_size_bytes: Optional[int]
    quality_score: Optional[float]
    version: int
    schema_info: Optional[dict]
    profile: Optional[dict]
    created_at: datetime

    model_config = {"from_attributes": True}


class DatasetListResponse(BaseModel):
    datasets: List[DatasetResponse]
    total: int


# ─── Database Connection ──────────────────────────────────────────────────────

class DatabaseConnectionCreate(BaseModel):
    name: str
    db_type: str  # postgresql | mysql | sqlite
    host: Optional[str] = None
    port: Optional[int] = None
    database_name: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None  # handled server-side, never returned
    ssl_enabled: bool = False


class DatabaseConnectionResponse(BaseModel):
    id: str
    name: str
    db_type: str
    host: Optional[str]
    port: Optional[int]
    database_name: Optional[str]
    username: Optional[str]
    ssl_enabled: bool
    is_active: bool
    last_tested_at: Optional[str]

    model_config = {"from_attributes": True}


class ConnectionTestResult(BaseModel):
    success: bool
    message: str
    latency_ms: Optional[int] = None


# ─── Conversation & Chat ──────────────────────────────────────────────────────

class ConversationCreate(BaseModel):
    workspace_id: str
    title: Optional[str] = None
    active_dataset_id: Optional[str] = None


class ConversationResponse(BaseModel):
    id: str
    workspace_id: str
    title: Optional[str]
    active_dataset_id: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class MessageResponse(BaseModel):
  id: str
  conversation_id: str
  role: str
  content: str
  # Read 'extra_metadata' from the ORM object, but present it as 'metadata' in JSON
  metadata: Optional[dict] = Field(None, validation_alias="extra_metadata")
  created_at: datetime

  model_config = {
      "from_attributes": True,
      "populate_by_name": True,  # Allows instantiating via keyword args if needed
  }


class ChatRequest(BaseModel):
    conversation_id: str
    message: str
    dataset_id: Optional[str] = None
    database_connection_id: Optional[str] = None


# ─── Agent ────────────────────────────────────────────────────────────────────

class AgentRunResponse(BaseModel):
    id: str
    conversation_id: str
    workspace_id: str
    user_prompt: str
    status: str
    plan: Optional[dict]
    final_response: Optional[str]
    total_tool_calls: int
    total_iterations: int
    execution_time_ms: Optional[int]
    error_message: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class ToolExecutionResponse(BaseModel):
    id: str
    tool_name: str
    arguments: Optional[dict]
    result: Optional[dict]
    status: str
    execution_time_ms: Optional[int]
    error_message: Optional[str]
    sequence_number: int
    created_at: datetime

    model_config = {"from_attributes": True}


# ─── Artifact ─────────────────────────────────────────────────────────────────
class ArtifactResponse(BaseModel):
  id: str
  artifact_type: str
  name: str
  data: Optional[dict]
  # Read 'extra_metadata' from the ORM object, but present it as 'metadata' in JSON
  metadata: Optional[dict] = Field(None, validation_alias="extra_metadata")
  created_at: datetime

  model_config = {
      "from_attributes": True,
      "populate_by_name": True,
  }

# ─── SSE / Streaming ──────────────────────────────────────────────────────────

class StreamEvent(BaseModel):
    event: str  # thinking | tool_start | tool_end | message | error | done
    data: Any


# ─── Tool Definitions ─────────────────────────────────────────────────────────

class ToolDefinition(BaseModel):
    name: str
    description: str
    input_schema: dict


class ToolCall(BaseModel):
    tool_name: str
    arguments: dict


class ToolResult(BaseModel):
    tool_name: str
    success: bool
    result: Optional[Any] = None
    error: Optional[str] = None
    execution_time_ms: Optional[int] = None


# ─── Visualization ────────────────────────────────────────────────────────────

class VisualizationSpec(BaseModel):
    type: str  # bar | line | scatter | histogram | box | heatmap | pie
    title: str
    x_column: Optional[str] = None
    y_column: Optional[str] = None
    color_column: Optional[str] = None
    data: List[Dict[str, Any]] = []
    config: Optional[dict] = None


# ─── Generic Response ─────────────────────────────────────────────────────────

class SuccessResponse(BaseModel):
    success: bool = True
    message: str


class ErrorResponse(BaseModel):
    success: bool = False
    error: str
    detail: Optional[str] = None
