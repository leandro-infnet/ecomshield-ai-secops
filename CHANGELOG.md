# 📝 Changelog

## Ainda não publicado — Assessment

- Log de pentest da API própria em loopback, com Nmap, Kiterunner, SQLmap em `GET /predictions/{id}` e `POST /predict`, verificação de BOLA, BFLA e parâmetros malformados e provas funcionais dos achados ACH-01 a ACH-03.
- Correção do ACH-05: `GET /predictions/{prediction_id}` rejeita com `422` identificadores fora de 1 a 2^63 − 1, que antes causavam `500`. Seis testes novos; suíte com 75 casos.
- Scripts `verificacao_autorizacao_local.py` e `poc_achados_locais.py` restritos a loopback, e `empacotar_entrega.py`, que monta o zip da entrega e recusa arquivos ou menções de uso privado.
- Relatório de segurança com cinco achados, resposta técnica com a causa raiz do ACH-05 e mapa de cobertura atualizado (51 critérios com evidência, 7 parciais e 4 pendentes).

## Ainda não publicado — TP4

- Notebook de classificação com TF-IDF, regressão logística, busca em grade e avaliação em teste reservado.
- `POST /classify` protegido por JWT, com pipeline carregado na inicialização e inferência sem gravação da mensagem.
- Agente de triagem com OpenAI Agents SDK e Gemini via Chat Completions, além de testes de integração e log parcial de segurança.

## 📊 Ainda não publicado — TP3

- Exercício 6: plano técnico T2 com TF-IDF, regressão logística, alternativa SVM, separação por grupos, avaliação e integração futura. Acordo com colega adversário, URL/IP e confirmação de acesso permanecem pendentes. Consolidação dos seis exercícios com matriz dos 12 itens da rubrica e limites das evidências.

- Exercício 5: pergunta de classificação formalizada, com descrições e distribuição das 27 intenções, contagens agregadas em CSV e justificativa do aprendizado supervisionado; limites de idioma, ambiguidades e vazamento documentados.

- Exercício 4: schemas OpenAPI completos, CSP por nonce e SRI nas interfaces; findings Medium corrigidos e revalidados em auditoria ZAP passiva autenticada, com zero High/Medium/Low no reteste. Ambiente sintético reproduzível e suíte ampliada para 39 casos.

- Exercício 3: workflow de segurança em push e pull request, Python 3.14 e job `security-tests`; instalação e testes verificados em ambiente limpo, com proteção de `main`. Evidências remotas consolidadas de falha controlada, bloqueio de merge, recuperação dos 37 testes e fechamento do PR temporário sem integração.

- Exercício 2: suíte de segurança ampliada para 37 casos, com autenticação nas duas rotas protegidas, BOLA nos dois sentidos, validação sem persistência indevida e recuperação do rate limiting; matriz de cobertura e evidência sanitizada da execução.

- Exercício 1: notebook de regressão simples e múltipla com divisão por grupos de textos, baseline da média, R², RMSE, residual plots e Q-Q plots.
- Resultados reproduzíveis em JSON, figura exportada e discussão das limitações da regressão para classificar intenções.
- Dependências de scikit-learn adicionadas sem atualização das dependências anteriores.

## 📦 Ainda não publicado — TP2

- API com validação JWT, armazenamento SQLModel, consulta de predição por proprietário, cabeçalhos HTTP, CORS e limite de tentativas de login.
- Testes de segurança com banco temporário e dados sintéticos.
- EDA executada com duplicatas, correlações, dispersão e teste Mann–Whitney; relatório separado.
- Auditoria ZAP passiva em modo seguro e análise de findings em `docs/security/`.
- Consultas e hash de senha executados fora do event loop; respostas 401, 404 e 429 documentadas no OpenAPI.
- Formulário de autenticação com rejeição de campos extras e compatibilidade OAuth2; regressão para headers de proxy forjados com `--no-proxy-headers` na execução local.
- Pré-requisito ajustado para Python 3.12+ e descrição dos testes separada da inspeção das consultas SQLModel.
