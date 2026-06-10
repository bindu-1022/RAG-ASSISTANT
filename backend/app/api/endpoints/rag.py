import json
import asyncio
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import List, AsyncGenerator

from backend.app.api.deps import get_current_user
from backend.app.models.database import get_db, User
from backend.app.models.schemas import AskRequest, AskResponse, SourceCitation, ChatMessageResponse
from backend.app.services.chat_service import ChatService
from backend.app.services.rag_service import RAGService
from backend.app.utils.logger import get_logger

logger = get_logger(__name__)

router = APIRouter()

@router.post("/ask", response_model=AskResponse)
def ask_question(
    request: AskRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Standard synchronous QA endpoint.
    Retrieves context, invokes LLM, writes messages to DB, and returns the response.
    """
    chat_service = ChatService(db)
    rag_service = RAGService(db)

    # 1. Resolve session
    if request.session_id:
        session = chat_service.get_session(request.session_id, current_user.id)
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Chat session not found or unauthorized"
            )
        session_id = session.id
    else:
        new_session = chat_service.create_session(user_id=current_user.id)
        session_id = new_session.id

    # 2. Retrieve history and save current user question
    history = chat_service.get_session_history(session_id)
    chat_service.add_message(session_id=session_id, role="user", content=request.question)

    # 3. Retrieve context chunks (hybrid retrieval + reranking)
    context_chunks = rag_service.retrieve_context(
        query=request.question,
        user_id=current_user.id,
        top_k=8,
        top_n=request.top_k
    )

    # 4. Generate grounded LLM response
    answer = rag_service.generate_answer(
        query=request.question,
        context_chunks=context_chunks,
        history=history
    )

    # 5. Format sources
    sources = []
    for c in context_chunks:
        meta = c["metadata"]
        sources.append(SourceCitation(
            filename=meta.get("filename", "Unknown Document"),
            page=meta.get("page_number"),
            text_snippet=c["text"][:200] + "...",  # Truncate snippet for response payload size
            score=c.get("score")
        ))

    # Convert sources to JSON-serializable structure for DB storage
    db_sources = [s.model_dump() for s in sources]
    
    # 6. Save assistant answer to DB
    chat_service.add_message(
        session_id=session_id,
        role="assistant",
        content=answer,
        sources=db_sources
    )

    # 7. Get final updated session history
    updated_history = chat_service.get_session_history(session_id)
    
    # Convert history models to response schemas
    history_response = [
        ChatMessageResponse.model_validate(msg) for msg in updated_history
    ]

    return AskResponse(
        answer=answer,
        sources=sources,
        session_id=session_id,
        history=history_response
    )


@router.post("/stream")
async def ask_question_stream(
    request: AskRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Asynchronous Server-Sent Events (SSE) streaming QA endpoint.
    Retrieves context, streams answer tokens, and saves dialog logs on completion.
    """
    chat_service = ChatService(db)
    rag_service = RAGService(db)

    # 1. Resolve session
    if request.session_id:
        session = chat_service.get_session(request.session_id, current_user.id)
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Chat session not found or unauthorized"
            )
        session_id = session.id
    else:
        new_session = chat_service.create_session(user_id=current_user.id)
        session_id = new_session.id

    # 2. Retrieve history and save user question to DB immediately
    history = chat_service.get_session_history(session_id)
    chat_service.add_message(session_id=session_id, role="user", content=request.question)

    # 3. Retrieve context chunks (hybrid retrieval + reranking)
    # Executed synchronously before streaming tokens to guarantee relevance
    context_chunks = rag_service.retrieve_context(
        query=request.question,
        user_id=current_user.id,
        top_k=8,
        top_n=request.top_k
    )

    # Format sources list
    sources = []
    for c in context_chunks:
        meta = c["metadata"]
        sources.append(SourceCitation(
            filename=meta.get("filename", "Unknown Document"),
            page=meta.get("page_number"),
            text_snippet=c["text"][:300] + "...",
            score=c.get("score")
        ))
    db_sources = [s.model_dump() for s in sources]

    async def sse_generator() -> AsyncGenerator[str, None]:
        full_answer = []
        
        # Send initial session data event
        initial_data = {
            "type": "session",
            "session_id": session_id,
            "sources": [s.model_dump() for s in sources]
        }
        yield f"data: {json.dumps(initial_data)}\n\n"
        await asyncio.sleep(0.01)

        try:
            # Generate and stream tokens
            async for token in rag_service.generate_answer_stream(
                query=request.question,
                context_chunks=context_chunks,
                history=history
            ):
                full_answer.append(token)
                yield f"data: {json.dumps({'type': 'token', 'content': token})}\n\n"
                # Mini yielding pause for smoother client-side typewriter rendering
                await asyncio.sleep(0.005)
                
            # Compile full answer
            compiled_answer = "".join(full_answer)
            
            # Save assistant message to SQLite
            chat_service.add_message(
                session_id=session_id,
                role="assistant",
                content=compiled_answer,
                sources=db_sources
            )
            
            # Yield final completion signal
            yield f"data: {json.dumps({'type': 'done'})}\n\n"
            
        except Exception as e:
            logger.error(f"Error in SSE token stream: {e}", exc_info=True)
            yield f"data: {json.dumps({'type': 'error', 'content': str(e)})}\n\n"

    return StreamingResponse(
        sse_generator(), 
        media_type="text/event-stream"
    )
