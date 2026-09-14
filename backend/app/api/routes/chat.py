"""Chat routes — creates conversations, runs agent with SSE streaming."""
from __future__ import annotations
import uuid
import json
import asyncio
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database.connections.db import get_db
from app.database.models.models import User, Workspace, Conversation, Message, AgentRun, AgentRunStatus, Dataset
from app.database.models.base import generate_uuid
from app.schemas.schemas import (
    ConversationCreate, ConversationResponse, ChatRequest, MessageResponse, AgentRunResponse
)
from app.api.dependencies import get_current_user
from app.agent.agent import AgentExecutor
from app.agent.state import AgentState
from app.core.logging import get_logger

router = APIRouter(prefix="/chat", tags=["chat"])
logger = get_logger(__name__)

_executor = AgentExecutor()


async def _build_dataset_context(dataset_id: str, db: AsyncSession) -> dict | None:
    """Build a compact dataset context to pass to the agent."""
    from app.tools.analysis.inspect_tools import get_dataset, register_dataset
    from app.data.loaders.file_loader import load_parquet, load_file_to_dataframe
    import os

    result = await db.execute(select(Dataset).where(Dataset.id == dataset_id))
    dataset = result.scalar_one_or_none()
    if not dataset:
        return None

    df = get_dataset(dataset_id)
    if df is None and dataset.file_path:
        try:
            parquet_path = dataset.file_path.rsplit(".", 1)[0] + ".parquet"
            if os.path.exists(parquet_path):
                df = load_parquet(parquet_path)
            else:
                df = load_file_to_dataframe(dataset.file_path, dataset.original_filename or "")
            register_dataset(dataset_id, df)
        except Exception as e:
            logger.warning("context_load_failed", error=str(e))
            return None

    if df is None:
        return None

    # Build compact context (schema + sample + stats — NOT full dataset)
    import numpy as np
    sample = df.head(50).fillna("").astype(str).to_dict(orient="records")
    num_df = df.select_dtypes(include=[np.number])
    stats = {}
    for col in num_df.columns:
        s = num_df[col].dropna()
        if len(s):
            stats[col] = {
                "min": float(s.min()) if not np.isnan(s.min()) else None,
                "max": float(s.max()) if not np.isnan(s.max()) else None,
                "mean": float(s.mean()) if not np.isnan(s.mean()) else None,
                "missing": int(df[col].isnull().sum()),
            }

    return {
        "dataset_id": dataset_id,
        "name": dataset.name,
        "row_count": len(df),
        "column_count": len(df.columns),
        "columns": [{"name": c, "dtype": str(df[c].dtype)} for c in df.columns],
        "sample_rows": sample,
        "numeric_stats": stats,
        "quality_score": dataset.quality_score,
    }


@router.post("/conversations", response_model=ConversationResponse, status_code=201)
async def create_conversation(
    data: ConversationCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    ws_result = await db.execute(select(Workspace).where(Workspace.id == data.workspace_id, Workspace.owner_id == current_user.id))
    if not ws_result.scalar_one_or_none():
        raise HTTPException(403, "Workspace not found")

    conv = Conversation(
        id=generate_uuid(),
        workspace_id=data.workspace_id,
        title=data.title,
        active_dataset_id=data.active_dataset_id,
    )
    db.add(conv)
    await db.commit()
    await db.refresh(conv)
    return conv


@router.get("/conversations/{conversation_id}/messages", response_model=list[MessageResponse])
async def get_messages(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Message).where(Message.conversation_id == conversation_id).order_by(Message.created_at)
    )
    return result.scalars().all()


@router.post("/conversations/{conversation_id}/stream")
async def stream_chat(
    conversation_id: str,
    request: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Stream agent execution via Server-Sent Events."""
    # Verify conversation
    conv_result = await db.execute(select(Conversation).where(Conversation.id == conversation_id))
    conv = conv_result.scalar_one_or_none()
    if not conv:
        raise HTTPException(404, "Conversation not found")

    # Verify workspace ownership
    ws_result = await db.execute(select(Workspace).where(Workspace.id == conv.workspace_id, Workspace.owner_id == current_user.id))
    if not ws_result.scalar_one_or_none():
        raise HTTPException(403, "Access denied")

    # Save user message
    user_msg = Message(
        id=generate_uuid(),
        conversation_id=conversation_id,
        role="user",
        content=request.message,
    )
    db.add(user_msg)
    await db.commit()

    # Dataset context
    dataset_id = request.dataset_id or conv.active_dataset_id
    dataset_context = None
    if dataset_id:
        dataset_context = await _build_dataset_context(dataset_id, db)

    # Create agent run record
    run_id = generate_uuid()
    agent_run = AgentRun(
        id=run_id,
        conversation_id=conversation_id,
        workspace_id=conv.workspace_id,
        user_prompt=request.message,
        status=AgentRunStatus.RUNNING,
    )
    db.add(agent_run)
    await db.commit()

    # Build agent state
    state = AgentState(
        run_id=run_id,
        workspace_id=conv.workspace_id,
        conversation_id=conversation_id,
        user_prompt=request.message,
        dataset_id=dataset_id,
    )

    async def event_generator():
        try:
            async for event in _executor.run_streaming(state, dataset_context):
                yield f"data: {json.dumps(event)}\n\n"
                await asyncio.sleep(0)

            # Persist final state
            async with db.begin():
                result = await db.execute(select(AgentRun).where(AgentRun.id == run_id))
                run = result.scalar_one_or_none()
                if run:
                    run.status = AgentRunStatus.COMPLETED
                    run.final_response = state.final_response
                    run.total_tool_calls = state.tool_call_count
                    run.total_iterations = state.iterations

            # Save assistant message
            if state.final_response:
                asst_msg = Message(
                    id=generate_uuid(),
                    conversation_id=conversation_id,
                    role="assistant",
                    content=state.final_response,
                    metadata={"artifacts": state.artifacts, "run_id": run_id},
                )
                db.add(asst_msg)
                await db.commit()

        except Exception as e:
            logger.error("stream_error", error=str(e), run_id=run_id)
            yield f"data: {json.dumps({'event': 'error', 'data': {'message': str(e)}})}\n\n"

            async with db.begin():
                result = await db.execute(select(AgentRun).where(AgentRun.id == run_id))
                run = result.scalar_one_or_none()
                if run:
                    run.status = AgentRunStatus.FAILED
                    run.error_message = str(e)

    return StreamingResponse(event_generator(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@router.get("/agent-runs/{run_id}", response_model=AgentRunResponse)
async def get_agent_run(
    run_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(AgentRun).where(AgentRun.id == run_id))
    run = result.scalar_one_or_none()
    if not run:
        raise HTTPException(404, "Agent run not found")
    return run
