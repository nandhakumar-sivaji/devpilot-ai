"""Queries for rows that belong to a workspace. Every function filters on the workspace id."""

import uuid
from typing import Any, TypeVar

from sqlalchemy import ColumnElement, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import NotFound
from app.schemas.common import PageParams

M = TypeVar("M")


def contains(column: Any, text: str) -> ColumnElement[bool]:
    """Case-insensitive match that treats % and _ as ordinary characters."""
    return column.icontains(text, autoescape=True)


async def fetch[M](db: AsyncSession, model: type[M], org_id: uuid.UUID, item_id: uuid.UUID, label: str) -> M:
    entity: Any = model
    row = await db.scalar(select(entity).where(entity.id == item_id, entity.organization_id == org_id))
    if row is None:
        raise NotFound(f"{label} not found.")
    return row


async def paginate[M](
    db: AsyncSession,
    model: type[M],
    org_id: uuid.UUID,
    page: PageParams,
    *filters: ColumnElement[bool],
    order: Any = None,
) -> tuple[list[M], int]:
    entity: Any = model
    where = [entity.organization_id == org_id, *filters]
    total = await db.scalar(select(func.count()).select_from(entity).where(*where)) or 0
    rows = await db.scalars(
        select(entity)
        .where(*where)
        .order_by(order if order is not None else entity.created_at.desc(), entity.id)
        .offset(page.offset)
        .limit(page.page_size)
    )
    return list(rows), total


async def count[M](db: AsyncSession, model: type[M], org_id: uuid.UUID, *filters: ColumnElement[bool]) -> int:
    entity: Any = model
    query = select(func.count()).select_from(entity).where(entity.organization_id == org_id, *filters)
    return await db.scalar(query) or 0
