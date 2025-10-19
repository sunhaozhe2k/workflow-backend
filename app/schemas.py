"""Pydantic schemas for validating API requests and responses."""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class TaskRead(BaseModel):
    id: int
    workflow_id: int
    name: str
    status: str
    result: Optional[Dict[str, Any]] = None
    details: Optional[str] = None

    class Config:
        orm_mode = True


class WorkflowBase(BaseModel):
    name: str = Field(..., description="Human readable workflow name")
    definition: Dict[str, Any] = Field(
        ..., description="Arbitrary workflow definition payload (stored as JSON)"
    )


class WorkflowCreate(WorkflowBase):
    pass


class WorkflowRead(WorkflowBase):
    id: int
    tasks: List[TaskRead] = []

    class Config:
        orm_mode = True


class WorkflowStartRequest(BaseModel):
    workflow_id: int = Field(..., description="Identifier of the workflow to execute")


class ExecutorStatusUpdate(BaseModel):
    task_id: int
    status: str
    details: Optional[str] = None


class ExecutorResult(BaseModel):
    task_id: int
    result: Dict[str, Any]


class WorkflowStartResponse(BaseModel):
    message: str
    workflow_id: int
    task_ids: List[int]
