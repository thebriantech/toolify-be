from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi_utils.cbv import cbv

from .schemas import ItemCreate, ItemUpdate
from .services import ItemService
from ..models import ItemPg
from app.logs import LogHandler
from app.modules.auth.permissions import access_control

router = APIRouter(prefix="/items", tags=["Items Management"])


@cbv(router)
class ItemRouter:
    logger = LogHandler.get_logger("general")
    _pg_svc = ItemService(ItemPg, "PostgreSQL", logger)

    @router.post("/", summary="Create item")
    @access_control()
    async def create_item(self, request: Request, data: ItemCreate):
        result = await self._pg_svc.create_item(data.model_dump())
        return JSONResponse(status_code=result["http_code"], content=result["content"])

    @router.get("/", summary="List all items")
    @access_control()
    async def get_all_items(self, request: Request):
        result = await self._pg_svc.get_all_items()
        return JSONResponse(status_code=result["http_code"], content=result["content"])

    @router.get("/{item_id}", summary="Get one item")
    @access_control()
    async def get_item(self, request: Request, item_id: str):
        result = await self._pg_svc.get_item(item_id)
        return JSONResponse(status_code=result["http_code"], content=result["content"])

    @router.put("/{item_id}", summary="Update item")
    @access_control()
    async def update_item(self, request: Request, item_id: str, data: ItemUpdate):
        result = await self._pg_svc.update_item(item_id, data.model_dump())
        return JSONResponse(status_code=result["http_code"], content=result["content"])

    @router.delete("/{item_id}", summary="Delete item")
    @access_control()
    async def delete_item(self, request: Request, item_id: str):
        result = await self._pg_svc.delete_item(item_id)
        return JSONResponse(status_code=result["http_code"], content=result["content"])
