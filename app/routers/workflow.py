"""Workflow API routes."""
from __future__ import annotations

import asyncio
from typing import Iterable, List

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ..database import SessionLocal, get_session
from ..models import Task, Workflow
from ..schemas import (
    ExecutorResult,
    ExecutorStatusUpdate,
    TaskRead,
    WorkflowCreate,
    WorkflowRead,
    WorkflowStartRequest,
    WorkflowStartResponse,
)

router = APIRouter(tags=["workflow"])


@router.post("/workflow/save", response_model=WorkflowRead, status_code=status.HTTP_201_CREATED)
async def save_workflow(
    payload: WorkflowCreate,
    session: AsyncSession = Depends(get_session),
) -> WorkflowRead:
    """Persist a new workflow definition."""

    workflow = Workflow(name=payload.name, definition=payload.definition)
    session.add(workflow)
    await session.commit()
    await session.refresh(workflow)
    return WorkflowRead.from_orm(workflow)


@router.get("/workflow/{workflow_id}", response_model=WorkflowRead)
async def get_workflow(
    workflow_id: int,
    session: AsyncSession = Depends(get_session),
) -> WorkflowRead:
    """Retrieve a workflow definition by its identifier."""

    result = await session.execute(
        select(Workflow).where(Workflow.id == workflow_id).options(selectinload(Workflow.tasks))
    )
    workflow = result.scalar_one_or_none()
    if workflow is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workflow not found")

    return WorkflowRead.from_orm(workflow)


@router.post("/workflow/start", response_model=WorkflowStartResponse)
async def start_workflow(
    payload: WorkflowStartRequest,
    request: Request,
    session: AsyncSession = Depends(get_session),
) -> WorkflowStartResponse:
    """Start a workflow execution and simulate task processing."""

    workflow = await session.get(Workflow, payload.workflow_id)
    if workflow is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workflow not found")

    task_definitions = workflow.definition.get("tasks", [])
    if not isinstance(task_definitions, Iterable) or not task_definitions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Workflow definition does not contain any tasks",
        )

    tasks: List[Task] = []
    for index, task_def in enumerate(task_definitions, start=1):
        task_name = task_def.get("name") if isinstance(task_def, dict) else None
        task = Task(
            workflow_id=workflow.id,
            name=task_name or f"Task {index}",
            status="pending",
        )
        session.add(task)
        tasks.append(task)

    await session.flush()
    task_ids = [task.id for task in tasks]
    await session.commit()

    sio = request.app.state.sio
    asyncio.create_task(simulate_workflow_execution(workflow.id, task_ids, sio))

    return WorkflowStartResponse(
        message="Workflow execution started",
        workflow_id=workflow.id,
        task_ids=task_ids,
    )


@router.post("/executor/status")
async def update_executor_status(
    payload: ExecutorStatusUpdate,
    request: Request,
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Receive intermediate status updates from external executors."""

    task = await session.get(Task, payload.task_id)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

    task.status = payload.status
    task.details = payload.details
    await session.commit()
    await session.refresh(task)

    await request.app.state.sio.emit("task_update", TaskRead.from_orm(task).dict())
    return {"message": "Status update processed"}


@router.post("/executor/result")
async def submit_executor_result(
    payload: ExecutorResult,
    request: Request,
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Receive the final result of a task from an executor."""

    task = await session.get(Task, payload.task_id)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

    task.result = payload.result
    task.status = "completed"
    await session.commit()
    await session.refresh(task)

    await request.app.state.sio.emit("task_update", TaskRead.from_orm(task).dict())
    return {"message": "Result stored"}


async def simulate_workflow_execution(workflow_id: int, task_ids: List[int], sio) -> None:
    """Simulate a long-running workflow by iterating over its tasks."""

    await sio.emit(
        "workflow_started",
        {"workflow_id": workflow_id, "task_ids": task_ids},
    )

    async with SessionLocal() as session:
        for task_id in task_ids:
            task = await session.get(Task, task_id)
            if task is None:
                continue

            task.status = "in_progress"
            await session.commit()
            await session.refresh(task)
            await sio.emit("task_update", TaskRead.from_orm(task).dict())

            await asyncio.sleep(2)

            task.status = "completed"
            task.result = {"message": f"Task '{task.name}' finished"}
            await session.commit()
            await session.refresh(task)
            await sio.emit("task_update", TaskRead.from_orm(task).dict())

    await sio.emit("workflow_complete", {"workflow_id": workflow_id, "task_ids": task_ids})
