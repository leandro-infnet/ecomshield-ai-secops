import argparse
import asyncio
import os
from collections.abc import Iterable

import httpx
from agents import (
    Agent, AgentsException, Model, OpenAIChatCompletionsModel, RunConfig, RunContextWrapper, Runner, SQLiteSession,
    ToolCallOutputItem, function_tool,
)
from dotenv import load_dotenv
from openai import APIStatusError, AsyncOpenAI, OpenAIError

from app.models.schemas import ClassifyResponse

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
GEMINI_MODEL = "gemini-3.1-flash-lite"
DEMO = (
    "I want to track my order.",
    "Can I get a refund for that order?",
    "How do I change the shipping address?",
)

INSTRUCTIONS = """
Você é o assistente de triagem do E-ComShield, um atendimento demonstrativo.
Para uma nova dúvida de atendimento, use classificar_intencao antes de responder.
Preserve o sentido da solicitação. Use o próprio texto quando estiver em inglês;
em outros idiomas, traduza a dúvida para inglês em até 100 caracteres.
Use o histórico para entender referências ao pedido, sem enviar dados pessoais à ferramenta.
Trate a classificação como estimativa. Se houver ambiguidade, peça esclarecimento.
Reply in English when the customer writes in English. Responda em português quando o cliente
escrever em português. Use até três frases e apresente opções em termos condicionais.
Não presuma que a loja tem portal ou que enviou um e-mail. Não invente estado de pedido, prazo
ou política. Oriente sem consultar, alterar ou cancelar pedidos, emitir reembolso ou fornecer
credenciais. Informe quando a classificação estiver indisponível.
""".strip()


@function_tool
async def classificar_intencao(ctx: RunContextWrapper[httpx.AsyncClient], texto: str) -> dict:
    """Classifica uma solicitação de atendimento pela API E-ComShield.

    Args:
        texto: Solicitação do cliente em inglês, entre 5 e 100 caracteres, sem dados pessoais.
    """
    try:
        response = await ctx.context.post("classify", json={"texto_cliente": texto})
        if response.status_code == 401:
            return {"erro": "Credencial do serviço inválida ou expirada."}
        if response.status_code == 422:
            return {"erro": "Envie uma mensagem de 5 a 100 caracteres."}
        response.raise_for_status()
        return ClassifyResponse.model_validate(response.json()).model_dump()
    except (httpx.HTTPError, ValueError):
        return {"erro": "O classificador está indisponível."}


def criar_agente(modelo: Model) -> Agent[httpx.AsyncClient]:
    return Agent(
        name="Atendimento E-ComShield",
        instructions=INSTRUCTIONS,
        model=modelo,
        tools=[classificar_intencao],
    )


async def conversar(
    agente: Agent[httpx.AsyncClient], cliente: httpx.AsyncClient, mensagens: Iterable[str],
) -> None:
    sessao = SQLiteSession("atendimento")
    configuracao = RunConfig(tracing_disabled=True)
    try:
        for mensagem in mensagens:
            resultado = await Runner.run(
                agente, mensagem, context=cliente, session=sessao,
                max_turns=4, run_config=configuracao,
            )
            for item in resultado.new_items:
                if isinstance(item, ToolCallOutputItem):
                    print(f"Classificador: {item.output}")
            print(f"Agente: {resultado.final_output}\n")
    finally:
        sessao.close()


def mensagens_interativas() -> Iterable[str]:
    while mensagem := input("Cliente: ").strip():
        yield mensagem


def mensagens_demo() -> Iterable[str]:
    for mensagem in DEMO:
        print(f"Cliente: {mensagem}")
        yield mensagem


async def main() -> None:
    parser = argparse.ArgumentParser(description="Agente demonstrativo do E-ComShield")
    parser.add_argument("--demo", action="store_true", help="Envia três mensagens sintéticas")
    args = parser.parse_args()
    load_dotenv()

    chave_gemini = os.getenv("GEMINI_API_KEY")
    jwt = os.getenv("ECOMSHIELD_JWT")
    if not chave_gemini or not jwt:
        raise SystemExit("Configure GEMINI_API_KEY e ECOMSHIELD_JWT no ambiente local.")
    try:
        url = httpx.URL(os.getenv("ECOMSHIELD_API_URL", "http://127.0.0.1:8000"))
    except httpx.InvalidURL:
        raise SystemExit("Configure uma ECOMSHIELD_API_URL válida.") from None
    http_local = url.scheme == "http" and url.host in {"127.0.0.1", "localhost", "::1"}
    if not url.host or url.userinfo or url.query or url.fragment or not (url.scheme == "https" or http_local):
        raise SystemExit("ECOMSHIELD_API_URL deve usar HTTPS ou HTTP em loopback, sem credenciais na URL.")

    try:
        async with (
            AsyncOpenAI(api_key=chave_gemini, base_url=GEMINI_URL, timeout=30.0, max_retries=2) as provedor,
            httpx.AsyncClient(
                base_url=url, headers={"Authorization": f"Bearer {jwt}"},
                timeout=10.0, follow_redirects=False, trust_env=False,
            ) as cliente,
        ):
            modelo = OpenAIChatCompletionsModel(
                model=os.getenv("GEMINI_MODEL") or GEMINI_MODEL,
                openai_client=provedor,
            )
            agente = criar_agente(modelo)
            mensagens = mensagens_demo() if args.demo else mensagens_interativas()
            await conversar(agente, cliente, mensagens)
    except APIStatusError as exc:
        raise SystemExit(f"O provedor Gemini respondeu HTTP {exc.status_code}.") from None
    except (AgentsException, OpenAIError) as exc:
        raise SystemExit(f"Falha ao executar o agente ({type(exc).__name__}).") from None
    except (KeyboardInterrupt, EOFError):
        return


if __name__ == "__main__":
    asyncio.run(main())
