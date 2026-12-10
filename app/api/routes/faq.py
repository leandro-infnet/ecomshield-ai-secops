from fastapi import APIRouter, Depends

from app.core.security import get_current_user
from app.models.schemas import ErrorResponse, FaqCategoria, FaqResponse

router = APIRouter()

FAQ_CATALOG: dict[FaqCategoria, dict[str, str]] = {
    "entrega": {
        "titulo": "Acompanhamento de entrega e endereço",
        "orientacao": "Consulte o código de rastreio nos detalhes do pedido ou verifique se a alteração de endereço ainda está disponível antes da postagem.",
        "observacao": "Prazos e disponibilidade de alteração dependem da transportadora e do estágio de expedição.",
    },
    "reembolso": {
        "titulo": "Solicitação e acompanhamento de reembolso",
        "orientacao": "Verifique se o pedido atende às condições de devolução e acompanhe o estorno no meio de pagamento utilizado.",
        "observacao": "O prazo de compensação varia conforme a instituição financeira e o método de pagamento.",
    },
    "cancelamento": {
        "titulo": "Cancelamento de pedido",
        "orientacao": "Pedidos ainda não enviados podem ser elegíveis para cancelamento direto; após o envio, a recusa na entrega ou devolução pode ser necessária.",
        "observacao": "Eventuais taxas ou prazos seguem a política vigente no momento da compra.",
    },
    "pagamento": {
        "titulo": "Meios de pagamento e fatura",
        "orientacao": "Confira os métodos aceitos, a confirmação do pagamento e a emissão da fatura nos registros do pedido.",
        "observacao": "Em caso de cobrança divergente, tenha o número do pedido em mãos ao acionar o suporte humano.",
    },
    "conta": {
        "titulo": "Cadastro, acesso e recuperação de senha",
        "orientacao": "Use a opção de recuperação de senha para redefinir o acesso e revise seus dados cadastrais após autenticação.",
        "observacao": "Por segurança, nunca compartilhe senhas ou códigos de verificação no chat.",
    },
    "atendimento": {
        "titulo": "Canais de atendimento humano",
        "orientacao": "Para solicitações que exijam consulta ou alteração de pedido, acione o suporte humano pelo canal oficial informado na loja.",
        "observacao": "O assistente demonstrativo não altera pedidos nem acessa dados pessoais de clientes.",
    },
}


@router.get(
    "/faq/{categoria}",
    summary="Consulta FAQ sintética por categoria",
    description="Exige JWT válido. Retorna orientação demonstrativa para uma categoria fechada de atendimento.",
    dependencies=[Depends(get_current_user)],
    responses={401: {"description": "Token ausente ou inválido", "model": ErrorResponse}},
)
def get_faq(categoria: FaqCategoria) -> FaqResponse:
    item = FAQ_CATALOG[categoria]
    return FaqResponse(categoria=categoria, **item)
