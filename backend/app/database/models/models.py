"""All database ORM models."""
from sqlalchemy import String, Text, Integer, Float, Boolean, JSON, ForeignKey, Enum as SAEnum
from sqlalchemy.orm import mapped_column, Mapped, relationship
from typing import Optional, List
import enum
from .base import Base, TimestampMixin, generate_uuid


class UserRole(str, enum.Enum):
    ADMIN = "admin"
    USER = "user"
    ANALYST = "analyst"
    VIEWER = "viewer"


class DatasetStatus(str, enum.Enum):
    UPLOADING = "uploading"
    PROCESSING = "processing"
    READY = "ready"
    ERROR = "error"


class AgentRunStatus(str, enum.Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ArtifactType(str, enum.Enum):
    CHART = "chart"
    TABLE = "table"
    CSV = "csv"
    EXCEL = "excel"
    PARQUET = "parquet"
    SQL = "sql"
    REPORT = "report"
    DATASET = "dataset"


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    username: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[Optional[str]] = mapped_column(String(255))
    role: Mapped[UserRole] = mapped_column(SAEnum(UserRole), default=UserRole.USER)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    workspaces: Mapped[List["Workspace"]] = relationship("Workspace", back_populates="owner")


class Workspace(Base, TimestampMixin):
    __tablename__ = "workspaces"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    owner_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)

    owner: Mapped[User] = relationship("User", back_populates="workspaces")
    datasets: Mapped[List["Dataset"]] = relationship("Dataset", back_populates="workspace")
    database_connections: Mapped[List["DatabaseConnection"]] = relationship("DatabaseConnection", back_populates="workspace")
    conversations: Mapped[List["Conversation"]] = relationship("Conversation", back_populates="workspace")


class Dataset(Base, TimestampMixin):
    __tablename__ = "datasets"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    workspace_id: Mapped[str] = mapped_column(String(36), ForeignKey("workspaces.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    original_filename: Mapped[Optional[str]] = mapped_column(String(500))
    source_type: Mapped[str] = mapped_column(String(50), nullable=False)  # csv, xlsx, json, parquet, database
    file_path: Mapped[Optional[str]] = mapped_column(String(1000))
    status: Mapped[DatasetStatus] = mapped_column(SAEnum(DatasetStatus), default=DatasetStatus.UPLOADING)
    row_count: Mapped[Optional[int]] = mapped_column(Integer)
    column_count: Mapped[Optional[int]] = mapped_column(Integer)
    file_size_bytes: Mapped[Optional[int]] = mapped_column(Integer)
    schema_info: Mapped[Optional[dict]] = mapped_column(JSON)
    profile: Mapped[Optional[dict]] = mapped_column(JSON)
    quality_score: Mapped[Optional[float]] = mapped_column(Float)
    version: Mapped[int] = mapped_column(Integer, default=1)
    parent_dataset_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("datasets.id"))
    error_message: Mapped[Optional[str]] = mapped_column(Text)

    workspace: Mapped[Workspace] = relationship("Workspace", back_populates="datasets")
    transformations: Mapped[List["Transformation"]] = relationship("Transformation", back_populates="dataset")
    artifacts: Mapped[List["Artifact"]] = relationship("Artifact", back_populates="source_dataset")


class DatabaseConnection(Base, TimestampMixin):
    __tablename__ = "database_connections"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    workspace_id: Mapped[str] = mapped_column(String(36), ForeignKey("workspaces.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    db_type: Mapped[str] = mapped_column(String(50), nullable=False)  # postgresql, mysql, sqlite
    host: Mapped[Optional[str]] = mapped_column(String(255))
    port: Mapped[Optional[int]] = mapped_column(Integer)
    database_name: Mapped[Optional[str]] = mapped_column(String(255))
    username: Mapped[Optional[str]] = mapped_column(String(255))
    encrypted_password: Mapped[Optional[str]] = mapped_column(Text)  # never returned to LLM
    ssl_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    last_tested_at: Mapped[Optional[str]] = mapped_column(String(50))
    schema_cache: Mapped[Optional[dict]] = mapped_column(JSON)

    workspace: Mapped[Workspace] = relationship("Workspace", back_populates="database_connections")


class Conversation(Base, TimestampMixin):
    __tablename__ = "conversations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    workspace_id: Mapped[str] = mapped_column(String(36), ForeignKey("workspaces.id"), nullable=False)
    title: Mapped[Optional[str]] = mapped_column(String(500))
    active_dataset_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("datasets.id"))

    workspace: Mapped[Workspace] = relationship("Workspace", back_populates="conversations")
    messages: Mapped[List["Message"]] = relationship("Message", back_populates="conversation")
    agent_runs: Mapped[List["AgentRun"]] = relationship("AgentRun", back_populates="conversation")


class Message(Base, TimestampMixin):
    __tablename__ = "messages"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    conversation_id: Mapped[str] = mapped_column(String(36), ForeignKey("conversations.id"), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False)  # user | assistant | system
    content: Mapped[str] = mapped_column(Text, nullable=False)
    extra_metadata: Mapped[Optional[dict]] = mapped_column(JSON)

    conversation: Mapped[Conversation] = relationship("Conversation", back_populates="messages")


class AgentRun(Base, TimestampMixin):
    __tablename__ = "agent_runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    conversation_id: Mapped[str] = mapped_column(String(36), ForeignKey("conversations.id"), nullable=False)
    workspace_id: Mapped[str] = mapped_column(String(36), ForeignKey("workspaces.id"), nullable=False)
    user_prompt: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[AgentRunStatus] = mapped_column(SAEnum(AgentRunStatus), default=AgentRunStatus.PENDING)
    plan: Mapped[Optional[dict]] = mapped_column(JSON)
    final_response: Mapped[Optional[str]] = mapped_column(Text)
    total_tool_calls: Mapped[int] = mapped_column(Integer, default=0)
    total_iterations: Mapped[int] = mapped_column(Integer, default=0)
    execution_time_ms: Mapped[Optional[int]] = mapped_column(Integer)
    error_message: Mapped[Optional[str]] = mapped_column(Text)
    llm_model: Mapped[Optional[str]] = mapped_column(String(100))

    conversation: Mapped[Conversation] = relationship("Conversation", back_populates="agent_runs")
    tool_executions: Mapped[List["ToolExecution"]] = relationship("ToolExecution", back_populates="agent_run")
    artifacts: Mapped[List["Artifact"]] = relationship("Artifact", back_populates="agent_run")


class ToolExecution(Base, TimestampMixin):
    __tablename__ = "tool_executions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    agent_run_id: Mapped[str] = mapped_column(String(36), ForeignKey("agent_runs.id"), nullable=False)
    tool_name: Mapped[str] = mapped_column(String(100), nullable=False)
    arguments: Mapped[Optional[dict]] = mapped_column(JSON)
    result: Mapped[Optional[dict]] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(20), default="pending")  # pending | success | error
    execution_time_ms: Mapped[Optional[int]] = mapped_column(Integer)
    error_message: Mapped[Optional[str]] = mapped_column(Text)
    sequence_number: Mapped[int] = mapped_column(Integer, default=0)

    agent_run: Mapped[AgentRun] = relationship("AgentRun", back_populates="tool_executions")


class Artifact(Base, TimestampMixin):
    __tablename__ = "artifacts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    agent_run_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("agent_runs.id"))
    source_dataset_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("datasets.id"))
    workspace_id: Mapped[str] = mapped_column(String(36), ForeignKey("workspaces.id"), nullable=False)
    artifact_type: Mapped[ArtifactType] = mapped_column(SAEnum(ArtifactType))
    name: Mapped[str] = mapped_column(String(500), nullable=False)
    file_path: Mapped[Optional[str]] = mapped_column(String(1000))
    data: Mapped[Optional[dict]] = mapped_column(JSON)
    extra_metadata: Mapped[Optional[dict]] = mapped_column(JSON)

    agent_run: Mapped[Optional[AgentRun]] = relationship("AgentRun", back_populates="artifacts")
    source_dataset: Mapped[Optional[Dataset]] = relationship("Dataset", back_populates="artifacts")


class Transformation(Base, TimestampMixin):
    __tablename__ = "transformations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    dataset_id: Mapped[str] = mapped_column(String(36), ForeignKey("datasets.id"), nullable=False)
    operation: Mapped[str] = mapped_column(String(100), nullable=False)
    parameters: Mapped[Optional[dict]] = mapped_column(JSON)
    affected_rows: Mapped[Optional[int]] = mapped_column(Integer)
    affected_columns: Mapped[Optional[list]] = mapped_column(JSON)
    description: Mapped[Optional[str]] = mapped_column(Text)
    result_summary: Mapped[Optional[dict]] = mapped_column(JSON)

    dataset: Mapped[Dataset] = relationship("Dataset", back_populates="transformations")


class AuditLog(Base, TimestampMixin):
    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    workspace_id: Mapped[Optional[str]] = mapped_column(String(36))
    user_id: Mapped[Optional[str]] = mapped_column(String(36))
    action: Mapped[str] = mapped_column(String(200), nullable=False)
    resource_type: Mapped[Optional[str]] = mapped_column(String(100))
    resource_id: Mapped[Optional[str]] = mapped_column(String(36))
    details: Mapped[Optional[dict]] = mapped_column(JSON)
    ip_address: Mapped[Optional[str]] = mapped_column(String(50))
