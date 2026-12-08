# E-ComShield — TP4

**Leandro Medeiros** · Projeto de Bloco: Análise e Segurança de Agentes de IA · Professor Ricardo Pires Mesquita · 7 dez. 2026

O E-ComShield classifica 27 intenções de atendimento em inglês. O modelo atingiu **0,9915 de macro-F1** no teste reservado, contra **0,0027** da baseline. O FastAPI carrega o pipeline treinado e o agente usa `/classify` como ferramenta autenticada. O log documenta a avaliação defensiva local e os itens adversariais pendentes.

[Repositório do projeto](https://github.com/leandro-infnet/ecomshield-ai-secops)

## 1. Classificação de intenções

O dataset Bitext contém 26.872 mensagens. Usamos `instruction` como entrada e `intent` como rótulo (BITEXT, [s. d.]). Normalizar caixa e espaços produziu 24.274 grupos para a separação. A primeira dobra de `StratifiedGroupKFold` reservou 5.375 mensagens para o teste. As outras 21.497 ficaram no desenvolvimento. Não houve grupos compartilhados entre desenvolvimento e teste. A validação interna do desenvolvimento usou quatro dobras agrupadas. Cópias normalizadas ficaram na mesma partição, mas mensagens com templates semelhantes ainda podem ocorrer nos dois conjuntos (SCIKIT-LEARN, [s. d.]b).

O pipeline ajusta o vocabulário e a representação TF-IDF dentro das dobras de treino. TF-IDF pondera cada termo pela frequência na mensagem e pela raridade no corpus de treino. A regressão logística usa essa representação para estimar a probabilidade de cada intenção. A busca em grade (`GridSearchCV`) avaliou nove combinações de `C` (0,5, 1 e 4) com unigramas, unigramas e bigramas, ou unigramas até trigramas. O melhor par foi **`C=4` e unigramas**. O macro-F1 médio de validação passou de 0,989288 para 0,991786, ganho de 0,002498. A seleção terminou antes da avaliação no teste reservado (SCIKIT-LEARN, [s. d.]a).

| Modelo no teste reservado | Acurácia | Macro-F1 | ROC-AUC macro OvR |
| --- | ---: | ---: | ---: |
| Classe mais frequente no desenvolvimento | 0,037209 | 0,002657 | 0,500000 |
| TF-IDF e regressão logística | 0,991442 | 0,991472 | 0,999988 |

Macro-F1 dá o mesmo peso a cada intenção. ROC-AUC macro *um-contra-resto* (OvR) mede a capacidade de ordenar exemplos de cada intenção acima dos demais, depois calcula a média entre as classes. Os resultados indicam aprendizado útil no corpus avaliado. A baixa variabilidade da escrita do corpus pode facilitar o desempenho. A matriz de confusão mostrou 13 casos de `cancel_order` classificados como `change_order`. Os F1 dessas classes foram 0,9588 e 0,9565. Como cancelar e alterar têm consequências diferentes, a interpretação desse par merece atenção antes de usar o sistema para automatizar ações.

O [notebook executado](../notebooks/03_classificacao_ecomshield.ipynb) contém o pipeline, as nove combinações, a matriz de confusão, precisão, recall, F1, suporte e ROC-AUC por classe. As métricas não medem calibração, desempenho em português nem reconhecimento de intenções fora das 27 classes.

## 2. Integração com FastAPI

`POST /classify` exige JWT válido e recebe `{"texto_cliente": "I want to track my order."}`. O contrato aceita texto de 5 a 100 caracteres após remover espaços nas extremidades e rejeita propriedades adicionais. A resposta inclui `intencao_prevista` e a `probabilidade` estimada. A rota consulta a identidade e serve a inferência sem gravar a mensagem. No [teste por HTTP local](../pentest/evidencias/api-local.txt), o Uvicorn respondeu `200` com JWT válido, `401` sem JWT e `422` para texto nulo.

O [artefato joblib](../artifacts/intent-classifier.joblib) contém tanto o TF-IDF quanto a regressão logística. O FastAPI o carrega uma vez por processo, na inicialização (MESQUITA, [s. d.]). A versão executada usa Python 3.14.4, scikit-learn 1.9.1 e joblib 1.6.0. O notebook registra o SHA-256 dos dados e do pipeline para identificação. Arquivos joblib devem vir de origem confiável, pois a desserialização pode executar código.

## 3. Agente de triagem

O [script do agente](../scripts/agente_atendimento.py) cria um `Agent`, executa `Runner.run` para cada mensagem e usa `@function_tool` para consultar `POST /classify` (OPENAI, [s. d.]a). A sessão em memória preserva o contexto entre os turnos. O adaptador `OpenAIChatCompletionsModel` aponta para o endpoint do Google, com `gemini-3.1-flash-lite` e chave Gemini (GOOGLE, [s. d.]). O JWT fica no cliente HTTP da ferramenta, fora da entrada do modelo de linguagem. O agente orienta o cliente e não tem ferramentas para executar ações sobre pedidos.

### Demonstração com Gemini

O `gemini-3.5-flash-lite` completou três turnos pelo endpoint compatível com Chat Completions. O agente consultou a API autenticada a cada turno. No segundo, o Gemini orientou sobre a política de devolução em resposta à referência ao mesmo pedido. O `gemini-3.1-flash-lite` permanece como padrão configurável e devolveu HTTP 503 durante as tentativas de validação. A [transcrição da execução real](../pentest/evidencias/agente-gemini.txt) contém as respostas completas.

| Turno | Mensagem sintética | Intenção retornada pela API | Probabilidade |
| --- | --- | --- | ---: |
| 1 | I want to track my order. | `track_order` | 0,6619 |
| 2 | Can I get a refund for that order? | `get_refund` | 0,9674 |
| 3 | How do I change the shipping address? | `change_shipping_address` | 0,9767 |

A suíte também tem uma execução com `ScriptedModel` para reproduzir três turnos sem depender do provedor. Ela confirma que mensagens anteriores chegam ao modelo de teste e que o JWT fica fora da entrada do modelo. As classificações também vêm da API real nessa execução (OPENAI, [s. d.]b). [Saída da suíte](../pentest/evidencias/pytest.txt)

## 4. Evidências de segurança e rubrica

A suíte local aprovou **56 casos**, incluindo autenticação, autorização por objeto, schema de entrada, carregamento do modelo, ausência de persistência em `/classify` e execução de três turnos no SDK. O [log parcial](../pentest/log_parcial.md) documenta o método, as respostas e as pendências. A API de um colega não estava disponível para esta entrega.

| Item de avaliação | Evidência ou situação |
| --- | --- |
| Pipeline e busca em grade | Nove combinações, com quatro dobras agrupadas. |
| Matriz, métricas por classe e ROC-AUC | Tabelas e matriz no notebook executado. |
| Comparação com baseline | Acurácia, macro-F1 e ROC-AUC no mesmo teste reservado. |
| `/classify` e autenticação JWT | Casos válidos e inválidos executados no FastAPI. |
| Serialização e inicialização | Pipeline no caminho do projeto e carregamento exercitado pelo teste. |
| `Agent`, `Runner` e ferramenta HTTP | Código do agente e teste de integração local. |
| Três turnos com intenções diferentes | Conversa executada com Gemini 3.5 Flash-Lite e inferência real na API. |
| Ataques JWT com `jwt_tool` | Pendente. A suíte própria verificou rejeição de credenciais inválidas. |
| Reconhecimento com Kiterunner e Nmap | Pendente. Há inventário das rotas declaradas no OpenAPI. |
| Autorização e fuzzing instrumental | Cobertura parcial. Há teste defensivo com duas contas e validação determinística de entradas. |
| Log com método, respostas e evidência | Log parcial e registro de terminal disponíveis. |
| Avaliação preliminar dos achados | Controles e limites documentados para o escopo exercitado. |

## Referências

BITEXT. *Bitext Customer Support LLM Chatbot Training Dataset*. [s. d.]. Disponível em: [Dataset no Hugging Face](https://huggingface.co/datasets/bitext/Bitext-customer-support-llm-chatbot-training-dataset). Acesso em: 7 dez. 2026.

GOOGLE. *OpenAI compatibility*. Gemini API, [s. d.]. Disponível em: [Chat Completions na Gemini API](https://ai.google.dev/gemini-api/docs/openai). Acesso em: 7 dez. 2026.

MESQUITA, Ricardo Pires. *Integração de Agentes de IA e Pentest Adversarial de APIs*. Material de aula, [s. d.], slides 3–4 e 8–9.

OPENAI. *Codex*. São Francisco: OpenAI, 2026. Disponível em: [OpenAI Codex](https://openai.com/codex/). Acesso em: 7 dez. 2026.

OPENAI. *Quickstart*. OpenAI Agents SDK, [s. d.]a. Disponível em: [Integração de agentes e ferramentas](https://openai.github.io/openai-agents-python/quickstart/). Acesso em: 7 dez. 2026.

OPENAI. *Testing*. OpenAI Agents SDK, [s. d.]b. Disponível em: [Testes de orquestração no Agents SDK](https://openai.github.io/openai-agents-python/testing/). Acesso em: 7 dez. 2026.

SCIKIT-LEARN. *GridSearchCV*. Scikit-learn 1.9.1, [s. d.]a. Disponível em: [Busca de hiperparâmetros](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.GridSearchCV.html). Acesso em: 7 dez. 2026.

SCIKIT-LEARN. *StratifiedGroupKFold*. Scikit-learn 1.9.1, [s. d.]b. Disponível em: [Divisão estratificada por grupos](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.StratifiedGroupKFold.html). Acesso em: 7 dez. 2026.
