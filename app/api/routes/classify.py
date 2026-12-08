from fastapi import APIRouter, Depends, Request

from app.core.security import get_current_user
from app.models.schemas import ClassifyRequest, ClassifyResponse, ErrorResponse

router = APIRouter()


@router.post(
    "/classify",
    summary="Classifica uma intenção de atendimento",
    description="Exige JWT válido. O modelo foi avaliado em textos em inglês. A rota não persiste a mensagem.",
    dependencies=[Depends(get_current_user)],
    responses={401: {"description": "Token ausente ou inválido", "model": ErrorResponse}},
)
def classify_intent(body: ClassifyRequest, request: Request) -> ClassifyResponse:
    pipeline = request.app.state.intent_classifier
    probabilities = pipeline.predict_proba([body.texto_cliente])[0]
    best = int(probabilities.argmax())
    return ClassifyResponse(
        intencao_prevista=str(pipeline.classes_[best]),
        probabilidade=float(probabilities[best]),
    )
