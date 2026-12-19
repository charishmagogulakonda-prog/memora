from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Account, Conversation, Customer, Message
from app.schemas.conversation import ConversationCreate, ConversationRead
from app.schemas.message import ChatTurnRead, MessageCreate, MessageRead
from app.services.ai_service import AIServiceError, generate_support_response
from app.services.auth_service import get_current_account

router = APIRouter(tags=["conversations", "messages"])


@router.post("/conversations", response_model=ConversationRead, status_code=status.HTTP_201_CREATED)
def create_conversation(
    payload: ConversationCreate,
    db: Session = Depends(get_db),
    account: Account = Depends(get_current_account),
) -> Conversation:
    customer = db.scalar(
        select(Customer).where(Customer.id == payload.customer_id, Customer.account_id == account.id)
    )
    if customer is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found")

    conversation = Conversation(customer_id=payload.customer_id, status="open")
    db.add(conversation)
    db.commit()
    db.refresh(conversation)
    return conversation


@router.get("/customers/{customer_id}/conversations", response_model=list[ConversationRead])
def list_customer_conversations(
    customer_id: int,
    db: Session = Depends(get_db),
    account: Account = Depends(get_current_account),
    limit: int = Query(default=100, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> list[Conversation]:
    customer = db.scalar(
        select(Customer).where(Customer.id == customer_id, Customer.account_id == account.id)
    )
    if customer is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found")

    statement = (
        select(Conversation)
        .where(Conversation.customer_id == customer_id)
        .order_by(Conversation.updated_at.desc(), Conversation.id.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(db.scalars(statement).all())


@router.post(
    "/conversations/{conversation_id}/messages",
    response_model=ChatTurnRead,
    status_code=status.HTTP_201_CREATED,
)
def create_message(
    conversation_id: int,
    payload: MessageCreate,
    db: Session = Depends(get_db),
    account: Account = Depends(get_current_account),
) -> ChatTurnRead:
    conversation = db.scalar(
        select(Conversation)
        .join(Customer, Conversation.customer_id == Customer.id)
        .where(Conversation.id == conversation_id, Customer.account_id == account.id)
    )
    if conversation is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")
    if conversation.status == "closed":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Cannot add messages to a closed conversation")

    message = Message(
        conversation_id=conversation_id,
        sender="customer",
        content=payload.content,
    )
    conversation.updated_at = datetime.now(timezone.utc)
    db.add(message)
    # Save the customer's message first so provider outages never lose their input.
    db.commit()
    db.refresh(message)

    recent_messages = list(
        db.scalars(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.desc(), Message.id.desc())
            .limit(20)
        ).all()
    )
    history = [
        {
            "role": "user" if recent.sender == "customer" else "assistant",
            "content": recent.content,
        }
        for recent in reversed(recent_messages)
    ]

    try:
        reply_text = generate_support_response(history)
    except AIServiceError as error:
        return ChatTurnRead(
            customer_message=MessageRead.model_validate(message),
            assistant_message=None,
            ai_error=str(error),
        )

    assistant_message = Message(
        conversation_id=conversation_id,
        sender="assistant",
        content=reply_text,
    )
    conversation.updated_at = datetime.now(timezone.utc)
    db.add(assistant_message)
    db.commit()
    db.refresh(assistant_message)

    return ChatTurnRead(
        customer_message=MessageRead.model_validate(message),
        assistant_message=MessageRead.model_validate(assistant_message),
    )


@router.get("/conversations/{conversation_id}/messages", response_model=list[MessageRead])
def list_messages(
    conversation_id: int,
    db: Session = Depends(get_db),
    account: Account = Depends(get_current_account),
    limit: int = Query(default=200, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[Message]:
    conversation_exists = db.scalar(
        select(Conversation.id)
        .join(Customer, Conversation.customer_id == Customer.id)
        .where(Conversation.id == conversation_id, Customer.account_id == account.id)
    )
    if conversation_exists is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")

    statement = (
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.asc(), Message.id.asc())
        .limit(limit)
        .offset(offset)
    )
    return list(db.scalars(statement).all())
