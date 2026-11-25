"""Natural-language assistant and trace replay routes."""

from fastapi import APIRouter, Depends, HTTPException
from spendwise_ai.agent import answer_question, read_trace
from spendwise_ai.config import GroqConfig
from spendwise_ai.schemas import AgentResponse, QuestionRequest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.session import get_db
from app.services.assistant_tools import DatabaseExpenseTools

router = APIRouter(prefix="/api/assistant", tags=["assistant"])


@router.post("/ask", response_model=AgentResponse)
async def ask(
    request: QuestionRequest, db: AsyncSession = Depends(get_db)
) -> AgentResponse:
    """Answer a question with database-backed evidence and a trace identifier."""
    return await answer_question(
        DatabaseExpenseTools(db),
        request,
        GroqConfig(
            api_key=settings.groq_api_key,
            model=settings.groq_model,
            input_cost_per_million=settings.groq_input_cost_per_million,
            output_cost_per_million=settings.groq_output_cost_per_million,
        ),
        settings.trace_dir,
    )


@router.get("/traces/{trace_id}")
async def trace(trace_id: str) -> dict[str, object]:
    """Return one secret-free execution trace for inspection."""
    record = read_trace(trace_id, settings.trace_dir)
    if record is None:
        raise HTTPException(status_code=404, detail="Trace not found")
    return record


@router.post("/traces/{trace_id}/replay", response_model=AgentResponse)
async def replay(trace_id: str, db: AsyncSession = Depends(get_db)) -> AgentResponse:
    """Re-run a saved question against the current expense records."""
    record = read_trace(trace_id, settings.trace_dir)
    if record is None:
        raise HTTPException(status_code=404, detail="Trace not found")
    return await answer_question(
        DatabaseExpenseTools(db),
        QuestionRequest(question=record["question"]),
        GroqConfig(
            api_key=settings.groq_api_key,
            model=settings.groq_model,
            input_cost_per_million=settings.groq_input_cost_per_million,
            output_cost_per_million=settings.groq_output_cost_per_million,
        ),
        settings.trace_dir,
    )
