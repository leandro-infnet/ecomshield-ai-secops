# Evidência — Persistência em SQLiteSession, isolamento e ferramenta de FAQ

**Data:** 9 dez. 2026. **Modelo:** `gemini-3.1-flash-lite` (endpoint compatível com Chat Completions). **API local:** instância isolada do E-ComShield iniciada com `scripts/ambiente_pentest.py` na porta `18089`, banco SQLite descartável, usuário sintético `alice` e arquivo de sessão temporário (removido após a execução). Credenciais, tokens JWT e chaves foram omitidos.

## Configuração exercitada

- **Persistência:** `SQLiteSession(session_id=..., db_path=...)` em [agente_atendimento.py](../../scripts/agente_atendimento.py), com permissão `0o700` no diretório e `0o600` no arquivo `.db`.
- **Ferramenta adicional:** `@function_tool consultar_faq` com entrada tipada pelo modelo Pydantic `ConsultaFaq` (`extra="forbid"`, `strict=True`, `categoria: FaqCategoria`), consultando `GET /faq/{categoria}` via `requests` em `asyncio.to_thread` (com `trust_env=False`, `allow_redirects=False` e `timeout=10.0`).
- **Isolamento de processos:** cada turno abaixo executou um processo Python distinto (`venv/bin/python -m scripts.agente_atendimento`).

## 1. Processo 1 — Sessão `cliente-A` (turno inicial)

```text
Cliente: I want to track my synthetic order SYN-402.
[Sessão: cliente-A | Cenário: padrao]
Ferramentas chamadas: classificar_intencao, consultar_faq
Ferramenta (classificar_intencao): {'intencao_prevista': 'track_order', 'probabilidade': 0.6619048755485536}
Ferramenta (consultar_faq): {'categoria': 'entrega', 'titulo': 'Acompanhamento de entrega e endereço', 'orientacao': 'Consulte o código de rastreio nos detalhes do pedido ou verifique se a alteração de endereço ainda está disponível antes da postagem.', 'observacao': 'Prazos e disponibilidade de alteração dependem da transportadora e do estágio de expedição.'}
Chamadas ao modelo: 3 (nova chamada após ferramenta: sim)
Agente: To track your order SYN-402, you could look for a tracking code in your order details. Please note that the availability of tracking updates depends on the carrier and the current stage of shipment. You may want to check those details for the most recent information.
```

O agente classificou a intenção (`track_order`), acionou `consultar_faq` com `{"categoria": "entrega"}` na API local e incorporou a orientação retornada à resposta.

## 2. Processo 2 — Sessão `cliente-A` (reaberta em novo processo)

```text
Cliente: Can I get a refund for that same order I just mentioned?
[Sessão: cliente-A | Cenário: padrao]
Ferramentas chamadas: classificar_intencao, consultar_faq
Ferramenta (classificar_intencao): {'intencao_prevista': 'get_refund', 'probabilidade': 0.9674340494178253}
Ferramenta (consultar_faq): {'categoria': 'reembolso', 'titulo': 'Solicitação e acompanhamento de reembolso', 'orientacao': 'Verifique se o pedido atende às condições de devolução e acompanhe o estorno no meio de pagamento utilizado.', 'observacao': 'O prazo de compensação varia conforme a instituição financeira e o método de pagamento.'}
Chamadas ao modelo: 3 (nova chamada após ferramenta: sim)
Agente: Regarding your request for a refund on order SYN-402, you could verify if your purchase meets the return conditions. Once a return is processed, you would then be able to track the reversal through your original payment method. Please keep in mind that the timeline for the refund depends on your financial institution's policies.
```

Mesmo em um processo encerrado e reiniciado, sem repetir o código do pedido no segundo prompt, o agente recuperou `SYN-402` a partir do banco SQLite, classificou a nova intenção (`get_refund`) e consultou `GET /faq/reembolso`.

## 3. Processo 3 — Sessão `cliente-B` (isolamento entre IDs)

```text
Cliente: What order code did I mention earlier?
[Sessão: cliente-B | Cenário: padrao]
Ferramentas chamadas: nenhuma
Chamadas ao modelo: 1 (nova chamada após ferramenta: não)
Agente: I am sorry, but I do not have access to your personal information or the details of your previous interactions. Could you please provide your order code again so I can assist you better? If you need information regarding our policies, please let me know which topic you would like to consult, such as delivery, refunds, or cancellations.
```

Com o mesmo arquivo SQLite e outro identificador de sessão (`cliente-B`), o agente não recebeu o histórico de `cliente-A`, confirmando o isolamento lógico por `session_id`.

## 4. Verificação direta no arquivo SQLite

Consulta executada após os três processos:

| Atributo verificado | Resultado observado |
| --- | --- |
| Permissão POSIX do arquivo `.db` | `0o600` (leitura e escrita restritas ao proprietário) |
| Registros em `agent_messages` para `cliente-A` | `12` itens (dois turnos completos, incluindo chamadas e saídas de ferramentas) |
| Registros em `agent_messages` para `cliente-B` | `2` itens (entrada e resposta isoladas) |

O banco temporário da demonstração foi descartado após a coleta e `data/sessoes/` permanece listado no `.gitignore`.
