from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi_utils.cbv import cbv

from .schemas import TaskCreate, TaskUpdate
from .services import TaskService
from ..models import TaskPg
from app.logs import LogHandler
from app.modules.auth.permissions import access_control

router = APIRouter(prefix="/tasks", tags=["Tasks Management"])


@cbv(router)
class TaskRouter:
    logger = LogHandler.get_logger("general")
    _pg_svc = TaskService(TaskPg, "PostgreSQL", logger)

    @router.post("/", summary="Create task")
    @access_control()
    async def create_task(self, request: Request, data: TaskCreate):
        result = await self._pg_svc.create_task(data.model_dump())
        return JSONResponse(status_code=result["http_code"], content=result["content"])

    @router.get("/", summary="List all tasks")
    @access_control()
    async def get_all_tasks(self, request: Request):
        result = await self._pg_svc.get_all_tasks()
        return JSONResponse(status_code=result["http_code"], content=result["content"])

    @router.get("/assignee/{assignee}", summary="Tasks by assignee")
    @access_control()
    async def get_tasks_by_assignee(self, request: Request, assignee: str):
        result = await self._pg_svc.get_tasks_by_assignee(assignee)
        return JSONResponse(status_code=result["http_code"], content=result["content"])

    @router.get("/{task_id}", summary="Get one task")
    @access_control()
    async def get_task(self, request: Request, task_id: str):
        result = await self._pg_svc.get_task(task_id)
        return JSONResponse(status_code=result["http_code"], content=result["content"])

    @router.put("/{task_id}", summary="Update task")
    @access_control()
    async def update_task(self, request: Request, task_id: str, data: TaskUpdate):
        result = await self._pg_svc.update_task(task_id, data.model_dump())
        return JSONResponse(status_code=result["http_code"], content=result["content"])

    @router.delete("/{task_id}", summary="Delete task")
    @access_control()
    async def delete_task(self, request: Request, task_id: str):
        result = await self._pg_svc.delete_task(task_id)
        return JSONResponse(status_code=result["http_code"], content=result["content"])
