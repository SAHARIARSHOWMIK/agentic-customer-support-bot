"""
Intent classification endpoint:
  POST /intent/classify - classify a raw message (no conversation needed;
                           used for testing/tuning, and called internally
                           by the chat workflow in later phases)
"""

from fastapi import APIRouter
from pydantic import BaseModel

from app.schemas import IntentClassification
from app.services.ai_intent import classify_intent

router = APIRouter(prefix="/intent", tags=["intent"])


class ClassifyRequest(BaseModel):
    message: str


class ClassifyResponse(BaseModel):
    classification: IntentClassification
    mode: str


@router.post("/classify", response_model=ClassifyResponse)
def classify(body: ClassifyRequest):
    """Classify a customer message into one of the 10 support intents.

    Confidence routing (applied by the calling workflow, not here):
      >= 0.80           -> continue automatically
      0.60 - 0.79       -> continue but flag for review
      < 0.60 or unknown -> ask clarification or escalate
    """
    result, raw_response = classify_intent(body.message)
    return ClassifyResponse(classification=result, mode=raw_response.get("mode", "unknown"))
