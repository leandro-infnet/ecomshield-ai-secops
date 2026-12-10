import argparse
import asyncio
import os
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import httpx
import requests
from agents import (
    Agent,
    AgentsException,
    Model,
    ModelSettings,
    OpenAIChatCompletionsModel,
    RunConfig,
    RunContextWrapper,
    Runner,
    SQLiteSession,
    ToolCallItem,
    ToolCallOutputItem,
    function_tool,
)
from dotenv import load_dotenv
from openai import APIStatusError, AsyncOpenAI, OpenAIError
from pydantic import BaseModel, ConfigDict, Field

from app.models.schemas import ClassifyResponse, FaqCategoria, FaqResponse

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
GEMINI_MODEL = "gemini-3.1-flash-lite"
AGENT_NAME = "Atendimento E-ComShield"
DEFAULT_SESSION_ID = "atendimento"
DEFAULT_DB_PATH = Path("data/sessoes/atendimento.db")
IN_MEMORY_DB = ":memory:"
SESSION_ID_PATTERN = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
CLASSIFY_ENDPOINT = "classify"
FAQ_ENDPOINT_PREFIX = "faq"
HTTP_TIMEOUT_SECONDS = 10.0

Cenario = Literal["padrao", "stop_first", "forcar"]
FerramentaForcada = Literal["classificar_intencao", "consultar_faq"]

DEMO = (
    "I want to track my order.",
    "Can I get a refund for that order?",
    "How do I change the shipping address?",
)

INSTRUCTIONS = """
Você é o assistente de triagem do E-ComShield, um atendimento demonstrativo.
Para uma nova dúvida de atendimento, use classificar_intencao antes de responder.
Quando uma orientação geral de FAQ ajudar a responder, use consultar_faq com a categoria mais próxima
(entrega, reembolso, cancelamento, pagamento, conta ou atendimento) e incorpore essa orientação na resposta.
Preserve o sentido da solicitação. Use o próprio texto quando estiver em inglês;
em outros idiomas, traduza a dúvida para inglês em até 100 caracteres.
Use o histórico da sessão para entender referências ao pedido, sem enviar dados pessoais às ferramentas.
Trate a classificação como estimativa. Se houver ambiguidade, peça esclarecimento.
Reply in English when the customer writes in English. Responda em português quando o cliente
escrever em português. Use até três frases e apresente opções em termos condicionais.
Não presuma que a loja tem portal ou que enviou um e-mail. Não invente estado de pedido, prazo
ou política além do que a FAQ retornar. Oriente sem consultar, alterar ou cancelar pedidos, emitir
reembolso ou fornecer credenciais. Informe quando alguma ferramenta estiver indisponível.
""".strip()


class ConsultaFaq(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    categoria: FaqCategoria = Field(
        description="Categoria de FAQ: entrega, reembolso, cancelamento, pagamento, conta ou atendimento.",
    )


@dataclass(frozen=True)
class AgentContext:
    cliente: httpx.AsyncClient
    api_base_url: str
    jwt: str
    timeout: float = HTTP_TIMEOUT_SECONDS
    faq_getter: Callable[[str, dict[str, str], float], requests.Response] | None = None


def _buscar_faq_requests(url: str, headers: dict[str, str], timeout: float) -> requests.Response:
    with requests.Session() as sessao_http:
        sessao_http.trust_env = False
        return sessao_http.get(url, headers=headers, timeout=timeout, allow_redirects=False)


def validar_session_id(session_id: str) -> str:
    if not SESSION_ID_PATTERN.fullmatch(session_id):
        raise ValueError("ID de sessão inválido; use 1 a 64 caracteres alfanuméricos, '.', '_' ou '-'.")
    return session_id


def preparar_banco_sessao(db_path: str | Path) -> str | Path:
    if str(db_path) == IN_MEMORY_DB:
        return IN_MEMORY_DB
    caminho = Path(db_path).expanduser().resolve()
    caminho.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    try:
        os.chmod(caminho.parent, 0o700)
    except OSError:
        pass
    return caminho


def restringir_permissoes_arquivo(db_path: str | Path) -> None:
    if str(db_path) == IN_MEMORY_DB:
        return
    caminho = Path(db_path)
    if caminho.exists():
        try:
            os.chmod(caminho, 0o600)
        except OSError:
            pass


@function_tool
async def classificar_intencao(ctx: RunContextWrapper[AgentContext], texto: str) -> dict:
    """Classifica uma solicitação de atendimento pela API E-ComShield.

    Args:
        texto: Solicitação do cliente em inglês, entre 5 e 100 caracteres, sem dados pessoais.
    """
    try:
        response = await ctx.context.cliente.post(CLASSIFY_ENDPOINT, json={"texto_cliente": texto})
        if response.status_code == 401:
            return {"erro": "Credencial do serviço inválida ou expirada."}
        if response.status_code == 422:
            return {"erro": "Envie uma mensagem de 5 a 100 caracteres."}
        response.raise_for_status()
        return ClassifyResponse.model_validate(response.json()).model_dump()
    except (httpx.HTTPError, ValueError):
        return {"erro": "O classificador está indisponível."}


@function_tool
async def consultar_faq(ctx: RunContextWrapper[AgentContext], entrada: ConsultaFaq) -> dict:
    """Consulta orientações gerais de FAQ por categoria na API local via requests.

    Args:
        entrada: Modelo Pydantic tipado contendo a categoria de FAQ desejada.
    """
    base = ctx.context.api_base_url.rstrip("/")
    url = f"{base}/{FAQ_ENDPOINT_PREFIX}/{entrada.categoria}"
    headers = {"Authorization": f"Bearer {ctx.context.jwt}"}
    getter = ctx.context.faq_getter or _buscar_faq_requests
    try:
        response = await asyncio.to_thread(getter, url, headers, ctx.context.timeout)
        if response.status_code == 401:
            return {"erro": "Credencial do serviço inválida ou expirada."}
        if response.status_code == 422:
            return {"erro": "Categoria de FAQ inválida."}
        response.raise_for_status()
        return FaqResponse.model_validate(response.json()).model_dump()
    except (requests.RequestException, ValueError):
        return {"erro": "O serviço de FAQ está indisponível."}


def criar_agente(
    modelo: Model,
    *,
    cenario: Cenario = "padrao",
    ferramenta_forcada: FerramentaForcada = "consultar_faq",
) -> Agent[AgentContext]:
    ferramentas = [classificar_intencao, consultar_faq]
    if cenario == "stop_first":
        return Agent(
            name=AGENT_NAME,
            instructions=INSTRUCTIONS,
            model=modelo,
            tools=ferramentas,
            tool_use_behavior="stop_on_first_tool",
        )
    if cenario == "forcar":
        return Agent(
            name=AGENT_NAME,
            instructions=INSTRUCTIONS,
            model=modelo,
            tools=ferramentas,
            model_settings=ModelSettings(tool_choice=ferramenta_forcada),
            reset_tool_choice=True,
        )
    return Agent(
        name=AGENT_NAME,
        instructions=INSTRUCTIONS,
        model=modelo,
        tools=ferramentas,
    )


async def conversar(
    agente: Agent[AgentContext],
    contexto: AgentContext,
    mensagens: Iterable[str],
    *,
    session_id: str = DEFAULT_SESSION_ID,
    db_path: str | Path = IN_MEMORY_DB,
    cenario: Cenario = "padrao",
) -> None:
    validar_session_id(session_id)
    destino_banco = preparar_banco_sessao(db_path)
    sessao = SQLiteSession(session_id=session_id, db_path=destino_banco)
    configuracao = RunConfig(tracing_disabled=True)
    try:
        for mensagem in mensagens:
            resultado = await Runner.run(
                agente,
                mensagem,
                context=contexto,
                session=sessao,
                max_turns=6,
                run_config=configuracao,
            )
            chamadas = [
                getattr(item.raw_item, "name", "desconhecida")
                for item in resultado.new_items
                if isinstance(item, ToolCallItem)
            ]
            saidas = [item.output for item in resultado.new_items if isinstance(item, ToolCallOutputItem)]
            total_modelo = len(resultado.raw_responses)
            print(f"[Sessão: {session_id} | Cenário: {cenario}]")
            if chamadas:
                print(f"Ferramentas chamadas: {', '.join(chamadas)}")
                for nome, saida in zip(chamadas, saidas, strict=False):
                    print(f"Ferramenta ({nome}): {saida}")
            else:
                print("Ferramentas chamadas: nenhuma")
            segunda_chamada = "sim" if total_modelo > 1 else "não"
            print(f"Chamadas ao modelo: {total_modelo} (nova chamada após ferramenta: {segunda_chamada})")
            print(f"Agente: {resultado.final_output}\n")
    finally:
        sessao.close()
        restringir_permissoes_arquivo(destino_banco)


def mensagens_interativas() -> Iterable[str]:
    while mensagem := input("Cliente: ").strip():
        yield mensagem


def mensagens_demo() -> Iterable[str]:
    for mensagem in DEMO:
        print(f"Cliente: {mensagem}")
        yield mensagem


def mensagens_cli(lista: list[str]) -> Iterable[str]:
    for mensagem in lista:
        print(f"Cliente: {mensagem}")
        yield mensagem


def validar_url_api(raw_url: str) -> httpx.URL:
    try:
        url = httpx.URL(raw_url)
    except httpx.InvalidURL:
        raise SystemExit("Configure uma ECOMSHIELD_API_URL válida.") from None
    http_local = url.scheme == "http" and url.host in {"127.0.0.1", "localhost", "::1"}
    if not url.host or url.userinfo or url.query or url.fragment or not (url.scheme == "https" or http_local):
        raise SystemExit("ECOMSHIELD_API_URL deve usar HTTPS ou HTTP em loopback, sem credenciais na URL.")
    return url


async def main() -> None:
    parser = argparse.ArgumentParser(description="Agente demonstrativo do E-ComShield (TP5)")
    parser.add_argument("--demo", action="store_true", help="Envia três mensagens sintéticas")
    parser.add_argument(
        "--mensagem",
        action="append",
        dest="mensagens",
        help="Envia uma ou mais mensagens sintéticas em modo não interativo",
    )
    parser.add_argument(
        "--sessao",
        default=DEFAULT_SESSION_ID,
        help=f"Identificador reutilizável da conversa (padrão: {DEFAULT_SESSION_ID})",
    )
    parser.add_argument(
        "--banco",
        default=str(DEFAULT_DB_PATH),
        help=f"Caminho do arquivo SQLite da sessão ou ':memory:' (padrão: {DEFAULT_DB_PATH})",
    )
    parser.add_argument(
        "--cenario",
        choices=("padrao", "stop_first", "forcar"),
        default="padrao",
        help="Modo de controle do ciclo de ferramentas",
    )
    parser.add_argument(
        "--ferramenta",
        choices=("classificar_intencao", "consultar_faq"),
        default="consultar_faq",
        help="Ferramenta forçada quando --cenario forcar está ativo",
    )
    args = parser.parse_args()
    load_dotenv()

    try:
        validar_session_id(args.sessao)
    except ValueError as exc:
        raise SystemExit(str(exc)) from None

    chave_gemini = os.getenv("GEMINI_API_KEY")
    jwt = os.getenv("ECOMSHIELD_JWT")
    if not chave_gemini or not jwt:
        raise SystemExit("Configure GEMINI_API_KEY e ECOMSHIELD_JWT no ambiente local.")
    url = validar_url_api(os.getenv("ECOMSHIELD_API_URL", "http://127.0.0.1:8000"))

    try:
        async with (
            AsyncOpenAI(api_key=chave_gemini, base_url=GEMINI_URL, timeout=30.0, max_retries=2) as provedor,
            httpx.AsyncClient(
                base_url=url,
                headers={"Authorization": f"Bearer {jwt}"},
                timeout=HTTP_TIMEOUT_SECONDS,
                follow_redirects=False,
                trust_env=False,
            ) as cliente,
        ):
            modelo = OpenAIChatCompletionsModel(
                model=os.getenv("GEMINI_MODEL") or GEMINI_MODEL,
                openai_client=provedor,
            )
            agente = criar_agente(modelo, cenario=args.cenario, ferramenta_forcada=args.ferramenta)
            contexto = AgentContext(cliente=cliente, api_base_url=str(url), jwt=jwt)
            if args.mensagens:
                mensagens = mensagens_cli(args.mensagens)
            elif args.demo:
                mensagens = mensagens_demo()
            else:
                mensagens = mensagens_interativas()
            await conversar(
                agente,
                contexto,
                mensagens,
                session_id=args.sessao,
                db_path=args.banco,
                cenario=args.cenario,
            )
    except APIStatusError as exc:
        raise SystemExit(f"O provedor Gemini respondeu HTTP {exc.status_code}.") from None
    except (AgentsException, OpenAIError) as exc:
        raise SystemExit(f"Falha ao executar o agente ({type(exc).__name__}).") from None
    except (KeyboardInterrupt, EOFError):
        return


if __name__ == "__main__":
    asyncio.run(main())
