"""AI Workspace conversations. They are private to the person who started them; saved results are shared."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Query
from sqlalchemy import select

from app.agents.registry import COORDINATOR
from app.api.deps import Db, Member, Viewer, Workspace
from app.core.errors import Conflict, NotFound
from app.models import AgentRun, Conversation, Message, Project
from app.repositories import tenant
from app.schemas.agents import (
    ConversationDetail,
    ConversationIn,
    ConversationOut,
    MessageIn,
    MessageOut,
)
from app.schemas.common import Page, PageParams
from app.schemas.workspace import AgentRunOut
from app.services import runs
from app.utils.redact import redact

router = APIRouter(prefix="/conversations", tags=["conversations"])


async def fetch(db: Db, ws: Workspace, conversation_id: uuid.UUID) -> Conversation:
    row = await tenant.fetch(db, Conversation, ws.org_id, conversation_id, "Conversation")
    if row.user_id != ws.user.id:
        raise NotFound("Conversation not found.")
    return row


async def detail(db: Db, conversation: Conversation) -> ConversationDetail:
    messages = list(
        await db.scalars(
            select(Message)
            .where(Message.conversation_id == conversation.id)
            .order_by(Message.created_at, Message.role.desc())
        )
    )
    latest = await db.scalar(
        select(AgentRun)
        .where(
            AgentRun.organization_id == conversation.organization_id,
            AgentRun.agent == COORDINATOR,
            AgentRun.input["conversation_id"].astext == str(conversation.id),
        )
        .order_by(AgentRun.created_at.desc())
        .limit(1)
    )
    return ConversationDetail(
        **ConversationOut.model_validate(conversation).model_dump(),
        messages=[MessageOut.model_validate(m) for m in messages],
        run=AgentRunOut.model_validate(latest) if latest and latest.status != "succeeded" else None,
    )


async def ask(db: Db, ws: Workspace, conversation: Conversation, text: str) -> None:
    text, _ = redact(text)
    data = {"message": text, "conversation_id": str(conversation.id)}
    run = await runs.create(
        db, ws.org_id, ws.user.id, COORDINATOR, data, "AI Workspace message", conversation.project_id
    )
    db.add(Message(conversation_id=conversation.id, role="user", content=text, agent_run_id=run.id))
    await runs.touch_conversation(db, conversation)
    await db.commit()
    await runs.dispatch(db, run)


@router.get("")
async def list_conversations(page: Annotated[PageParams, Query()], ws: Viewer, db: Db) -> Page[ConversationOut]:
    rows, total = await tenant.paginate(
        db,
        Conversation,
        ws.org_id,
        page,
        Conversation.user_id == ws.user.id,
        order=Conversation.updated_at.desc(),
    )
    items = [ConversationOut.model_validate(r) for r in rows]
    return Page(items=items, total=total, page=page.page, page_size=page.page_size)


@router.post("", status_code=202)
async def start_conversation(data: ConversationIn, ws: Member, db: Db) -> ConversationDetail:
    await runs.ensure_ready()
    if data.project_id:
        await tenant.fetch(db, Project, ws.org_id, data.project_id, "Project")
    title, _ = redact(data.message)
    conversation = Conversation(
        organization_id=ws.org_id,
        user_id=ws.user.id,
        project_id=data.project_id,
        title=title.splitlines()[0][:120],
    )
    db.add(conversation)
    await db.flush()
    await ask(db, ws, conversation, data.message)
    return await detail(db, conversation)


@router.get("/{conversation_id}")
async def get_conversation(conversation_id: uuid.UUID, ws: Viewer, db: Db) -> ConversationDetail:
    await runs.expire_stale(db, ws.org_id)
    return await detail(db, await fetch(db, ws, conversation_id))


@router.post("/{conversation_id}/messages", status_code=202)
async def send_message(conversation_id: uuid.UUID, data: MessageIn, ws: Member, db: Db) -> ConversationDetail:
    await runs.ensure_ready()
    conversation = await fetch(db, ws, conversation_id)
    current = (await detail(db, conversation)).run
    if current and current.status in ("queued", "running"):
        raise Conflict("Wait for the answer to your last message.")
    await ask(db, ws, conversation, data.message)
    return await detail(db, conversation)


@router.delete("/{conversation_id}", status_code=204)
async def delete_conversation(conversation_id: uuid.UUID, ws: Member, db: Db) -> None:
    await db.delete(await fetch(db, ws, conversation_id))
    await db.commit()
