"""
Внутренние роуты модуля media.

Доступны только внутри кластера (network-level).
Без JWT-авторизации — доступ ограничивается
Docker network / k8s NetworkPolicy.
Не проверяют is_public — отдают любой файл по ID.
"""

import uuid

from fastapi import APIRouter, Depends, Form, UploadFile, status
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.dependencies import get_db_session, get_media_service
from src.modules.media.schemas.api import FileRead, FileUploadResponse
from src.modules.media.service import MediaService

router = APIRouter()


@router.post(
    "/upload",
    response_model=FileUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="[Internal] Загрузить файл",
)
async def upload_file(
    file: UploadFile,
    is_public: bool = Form(default=False),
    session: AsyncSession = Depends(get_db_session),
    service: MediaService = Depends(get_media_service),
) -> FileUploadResponse:
    """Загрузить файл (без JWT, network-level доступ)."""
    data = await file.read()
    stored_file = await service.upload(
        session=session,
        filename=file.filename or "unnamed",
        data=data,
        content_type=file.content_type or "application/octet-stream",
        is_public=is_public,
    )
    return stored_file


@router.get(
    "/{file_id}",
    response_model=FileRead,
    summary="[Internal] Метаданные файла",
)
async def get_file(
    file_id: uuid.UUID,
    session: AsyncSession = Depends(get_db_session),
    service: MediaService = Depends(get_media_service),
) -> FileRead:
    """Метаданные любого файла (включая приватные)."""
    return await service.get(session, file_id)


@router.get(
    "/{file_id}/download",
    summary="[Internal] Скачать файл",
)
async def download_file(
    file_id: uuid.UUID,
    session: AsyncSession = Depends(get_db_session),
    service: MediaService = Depends(get_media_service),
):
    """Скачать любой файл (включая приватные)."""
    stored_file, data = await service.download(session, file_id)
    return Response(
        content=data,
        media_type=stored_file.content_type,
        headers={
            "Content-Disposition": f'attachment; filename="{stored_file.filename}"'
        },
    )


@router.delete(
    "/{file_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="[Internal] Удалить файл",
)
async def delete_file(
    file_id: uuid.UUID,
    session: AsyncSession = Depends(get_db_session),
    service: MediaService = Depends(get_media_service),
) -> None:
    """Удалить файл (без JWT)."""
    await service.delete(session, file_id)
