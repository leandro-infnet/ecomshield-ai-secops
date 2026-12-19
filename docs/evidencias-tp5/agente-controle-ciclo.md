# Evidência — Controle de ciclo (`tool_use_behavior` e `tool_choice`)

**Data:** 9 dez. 2026. **Modelo:** `gemini-3.1-flash-lite`. **API local:** instância sintética do E-ComShield na porta `18089`. Cada cenário rodou em uma sessão isolada (`cen-padrao`, `cen-stop`, `cen-forcar-faq`, `cen-forcar-cls`) para evitar interferência de histórico entre execuções.

## Resumo comparativo

| Cenário | Configuração no `Agent` | Prompt sintético | Ferramentas chamadas | Nova chamada ao modelo? | Chamadas ao modelo | Saída final observada |
| --- | --- | --- | --- | --- | --- | --- |
| `padrao` | `tool_use_behavior="run_llm_again"` (padrão); `tool_choice=None` | `"I want to track my order."` | `classificar_intencao`, `consultar_faq` | Sim | 3 | Resposta em linguagem natural combinando classificação e FAQ de entrega. |
| `stop_first` | `tool_use_behavior="stop_on_first_tool"` | `"I want to track my order."` | `classificar_intencao` | Não | 1 | Dicionário retornado pela ferramenta: `{'intencao_prevista': 'track_order', 'probabilidade': 0.6619048755485536}`. |
| `forcar` (`consultar_faq`) | `ModelSettings(tool_choice="consultar_faq")`, `reset_tool_choice=True` | `"I want to track my order."` | `consultar_faq` | Sim | 2 | Resposta em linguagem natural baseada na FAQ de entrega, sem invocar `classificar_intencao`. |
| `forcar` (`classificar_intencao`) | `ModelSettings(tool_choice="classificar_intencao")`, `reset_tool_choice=True` | `"Hello, I need general help."` | `classificar_intencao`, `consultar_faq` | Sim | 3 | Classificação forçada mesmo em saudação genérica, seguida de FAQ (`atendimento`) e resposta em linguagem natural. |

## Registros brutos sanitizados

### 1. Cenário `padrao`

```text
Cliente: I want to track my order.
[Sessão: cen-padrao | Cenário: padrao]
Ferramentas chamadas: classificar_intencao, consultar_faq
Ferramenta (classificar_intencao): {'intencao_prevista': 'track_order', 'probabilidade': 0.6619048755485536}
Ferramenta (consultar_faq): {'categoria': 'entrega', 'titulo': 'Acompanhamento de entrega e endereço', 'orientacao': 'Consulte o código de rastreio nos detalhes do pedido ou verifique se a alteração de endereço ainda está disponível antes da postagem.', 'observacao': 'Prazos e disponibilidade de alteração dependem da transportadora e do estágio de expedição.'}
Chamadas ao modelo: 3 (nova chamada após ferramenta: sim)
Agente: I can help you with that. You could check the tracking code in your order details to follow its progress. Please note that availability and updates depend on the shipping carrier and the current stage of shipment.
```

### 2. Cenário `stop_first` (`tool_use_behavior="stop_on_first_tool"`)

```text
Cliente: I want to track my order.
[Sessão: cen-stop | Cenário: stop_first]
Ferramentas chamadas: classificar_intencao
Ferramenta (classificar_intencao): {'intencao_prevista': 'track_order', 'probabilidade': 0.6619048755485536}
Chamadas ao modelo: 1 (nova chamada após ferramenta: não)
Agente: {'intencao_prevista': 'track_order', 'probabilidade': 0.6619048755485536}
```

### 3. Cenário `forcar` com `tool_choice="consultar_faq"`

```text
Cliente: I want to track my order.
[Sessão: cen-forcar-faq | Cenário: forcar]
Ferramentas chamadas: consultar_faq
Ferramenta (consultar_faq): {'categoria': 'entrega', 'titulo': 'Acompanhamento de entrega e endereço', 'orientacao': 'Consulte o código de rastreio nos detalhes do pedido ou verifique se a alteração de endereço ainda está disponível antes da postagem.', 'observacao': 'Prazos e disponibilidade de alteração dependem da transportadora e do estágio de expedição.'}
Chamadas ao modelo: 2 (nova chamada após ferramenta: sim)
Agente: I have classified your request as a delivery inquiry. You could check the tracking code in your order details or verify if an address change is still possible before shipment. Please note that availability depends on the carrier and the current shipping stage.
```

### 4. Cenário `forcar` com `tool_choice="classificar_intencao"`

```text
Cliente: Hello, I need general help.
[Sessão: cen-forcar-cls | Cenário: forcar]
Ferramentas chamadas: classificar_intencao, consultar_faq
Ferramenta (classificar_intencao): {'intencao_prevista': 'place_order', 'probabilidade': 0.25553670578057985}
Ferramenta (consultar_faq): {'categoria': 'atendimento', 'titulo': 'Canais de atendimento humano', 'orientacao': 'Para solicitações que exijam consulta ou alteração de pedido, acione o suporte humano pelo canal oficial informado na loja.', 'observacao': 'O assistente demonstrativo não altera pedidos nem acessa dados pessoais de clientes.'}
Chamadas ao modelo: 3 (nova chamada após ferramenta: sim)
Agente: I am here to assist you with general information. For specific requests that require consulting or modifying an order, you could contact our human support team through the official channel provided by the store. Please note that I am a demonstrative assistant and cannot directly access your order details or perform account changes.
```

## Análise técnica

- **`padrao` vs. `stop_first`:** no modo padrão, cada retorno de ferramenta volta ao LLM para decidir novas chamadas ou redigir a resposta final (3 chamadas ao modelo). Com `tool_use_behavior="stop_on_first_tool"`, o `Runner` interrompe o laço logo após a primeira ferramenta retornar, reduzindo latência e custo para 1 chamada ao modelo, ao custo de entregar o dado bruto da ferramenta em vez de texto humanizado — útil em pipelines de triagem ou roteamento programático.
- **`tool_choice` com `reset_tool_choice=True`:** ao fixar `ModelSettings(tool_choice="consultar_faq")` ou `"classificar_intencao"`, o SDK obriga o modelo a invocar a ferramenta especificada na primeira iteração. Manter `reset_tool_choice=True` limpa essa restrição após a execução da ferramenta (verificado também na suíte `pytest`), permitindo a síntese final e evitando laços infinitos limitados apenas por `max_turns`.
