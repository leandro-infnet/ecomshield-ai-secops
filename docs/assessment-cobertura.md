# Assessment do E-ComShield — cobertura e evidências

Reuni aqui as evidências dos 62 critérios da avaliação final do E-ComShield. Marquei como **com evidência** os itens demonstrados no escopo indicado, como **parciais** os que ainda precisam de complemento e como **pendentes** os que ainda dependem de evidência ou confirmação.

Os registros de segurança abrangem revisão de código, verificações defensivas locais da API própria e um exercício em laboratório educacional. Os resultados se aplicam ao alvo e à versão de cada registro. A aceitação das evidências locais e de laboratório para critérios de avaliação entre colegas depende do professor.

## 1. Dados, API autenticada e arquitetura

| Item | Critério | Situação | Evidência ou lacuna |
| --- | --- | --- | --- |
| 1.01 | Dataset com texto, intenção e pelo menos 500 amostras | Com evidência | 26.872 registros com as colunas `instruction` e `intent`. [Relatório de EDA](eda/tp2.md). |
| 1.02 | Fonte, licença e justificativa da escolha | Com evidência | Origem Bitext, licença CDLA-Sharing-1.0 informada pela fonte e justificativa pelo alinhamento entre os rótulos e a tarefa. [Relatório de EDA](eda/tp2.md). |
| 1.03 | Inspeção de dimensões, tipos, descritivas e ausentes | Com evidência | Células de inspeção e resultados salvos. [Notebook de EDA](../notebooks/01_eda_ecomshield.ipynb). |
| 1.04 | Pelo menos três visualizações relevantes | Com evidência | Barras por intenção, histograma, boxplot, mapa de calor e dispersão. [Relatório de EDA](eda/tp2.md). |
| 1.05 | Três hipóteses sobre intenções no notebook | Com evidência | Hipóteses sobre reclamação e contato com atendimento, troca e edição de conta e comprimento por intenção. O teste formal cobre a primeira hipótese. [Notebook de EDA](../notebooks/01_eda_ecomshield.ipynb). |
| 1.06 | Uvicorn e as três rotas iniciais | Com evidência | Execução local histórica com requisições HTTP. [Auditoria e registros do TP3](security/tp3-auditoria-final.md). |
| 1.07 | `POST /predict` com 401 sem token e 200 com token válido | Com evidência | Respostas registradas para a API local e casos na suíte. [Auditoria do TP3](security/tp3-auditoria-final.md), [testes](../tests/test_security.py). |
| 1.08 | DFD com entradas, saídas, componentes e fronteiras | Com evidência | Diagrama e descrição dos fluxos. [DFD](architecture/dfd.md). |
| 1.09 | Análise CIA de pelo menos três componentes | Com evidência | Confidencialidade, integridade e disponibilidade por componente. [Análise de ameaças](security/stride.md). |
| 1.10 | Repositório organizado e acessível ao professor | Com evidência | Consultei sem credenciais o repositório e a revisão `5d8c059` pelo GitHub. As duas consultas retornaram HTTP 200. [Repositório](https://github.com/leandro-infnet/ecomshield-ai-secops), [revisão conferida](https://github.com/leandro-infnet/ecomshield-ai-secops/commit/5d8c059c89ec8fbce10c8ac4e4c2b57176ad2b9e). |
| 1.11 | README com instalação e execução | Com evidência | Início rápido, pré-requisitos e fluxos da API e do agente. [README](../README.md). |

## 2. Estatística, controles da API e ZAP

| Item | Critério | Situação | Evidência ou lacuna |
| --- | --- | --- | --- |
| 2.01 | Mapa de calor de correlação com Seaborn | Com evidência | Correlação de Pearson entre contagens do texto. [Notebook de EDA](../notebooks/01_eda_ecomshield.ipynb). |
| 2.02 | Teste formal com SciPy e interpretação do p-valor | Com evidência | Mann–Whitney U sobre comprimento das mensagens e interpretação do resultado. [Relatório de EDA](eda/tp2.md). |
| 2.03 | Interpretação acessível ligada à hipótese do TP1 | Com evidência | O relatório explica a hipótese de mensagens mais curtas e o resultado na direção oposta à prevista. [Relatório de EDA](eda/tp2.md). |
| 2.04 | Campos extras rejeitados com 422 | Com evidência | Verificação de resposta e ausência de persistência no cenário testado. [Testes](../tests/test_security.py), [auditoria do TP3](security/tp3-auditoria-final.md). |
| 2.05 | Autorização por proprietário em recursos por ID | Com evidência | Verificação local com duas contas e recurso de proprietário distinto. [Testes](../tests/test_security.py). |
| 2.06 | HSTS, X-Frame-Options e X-Content-Type-Options | Com evidência | Cabeçalhos verificados nas respostas da API. [Testes](../tests/test_security.py), [auditoria do TP3](security/tp3-auditoria-final.md). |
| 2.07 | `POST /auth/token` retorna 429 no limite | Com evidência | Bloqueio e recuperação após a janela no cenário local. [Testes](../tests/test_security.py). |
| 2.08 | Limite e justificativa técnica documentados | Com evidência | Cinco tentativas por IP de conexão em 60 segundos e limites da estratégia por processo. [README](../README.md). |
| 2.09 | Relatório ZAP exportado | Com evidência | Exportação passiva do TP3, com escopo local. [Relatório ZAP em JSON](security/tp3/zap-report.json). |
| 2.10 | Impacto e tratamento de cada alerta Medium ou High | Com evidência | Quatro tipos Medium identificados no TP3, com correções e reteste passivo. [Auditoria do TP3](security/tp3-auditoria-final.md). |
| 2.11 | Relatório de EDA com as cinco seções exigidas | Com evidência | Problema, dados, análise, insights e próximos passos. [Relatório de EDA](eda/tp2.md). |
| 2.12 | EDA conectada à tarefa de classificação | Com evidência | Os resultados fundamentam o papel das características do texto e a divisão por grupos. [Relatório de EDA](eda/tp2.md), [pergunta de classificação](classificacao-tp3.md). |

## 3. Regressão, testes e preparação preditiva

| Item | Critério | Situação | Evidência ou lacuna |
| --- | --- | --- | --- |
| 3.01 | Pipeline de pré-processamento e regressão linear múltipla | Com evidência | Regressão simples e múltipla no notebook executado. [Notebook de regressão](../notebooks/02_regressao_ecomshield.ipynb). |
| 3.02 | R² e RMSE calculados e interpretados | Com evidência | Comparação com baseline e interpretação em caracteres. [Relatório de regressão](eda/tp3-regressao.md). |
| 3.03 | Limite da regressão para classificar intenções | Com evidência | O alvo da regressão é numérico e as intenções são categorias nominais. [Pergunta de classificação](classificacao-tp3.md), [relatório de regressão](eda/tp3-regressao.md). |
| 3.04 | Pelo menos cinco testes de segurança nas áreas exigidas | Com evidência | Casos de autenticação, isolamento por proprietário, entradas inválidas e rate limiting. [Suíte](../tests/test_security.py). |
| 3.05 | Workflow GitHub Actions de execução automática | Com evidência | Workflow versionado e documentação da verificação histórica. [Configuração](../.github/workflows/security-tests.yml), [registro de CI](security/tp3-ci.md). |
| 3.06 | Suíte aprovada com `pytest tests/ -v` | Com evidência | No Assessment, `venv/bin/python -m pytest tests/ -v` registrou 69 testes aprovados em 35,53 s. [Suíte](../tests/test_security.py), [log histórico do TP5](../pentest/evidencias/pytest-tp5.txt). |
| 3.07 | Classes e distribuição no dataset | Com evidência | Tabela com as 27 intenções e contagens. [Pergunta de classificação](classificacao-tp3.md). |
| 3.08 | Justificativa do aprendizado supervisionado | Com evidência | Justificativa ligada aos rótulos e às limitações da análise anterior. [Pergunta de classificação](classificacao-tp3.md). |
| 3.09 | Modelo candidato e engenharia de atributos no plano T2 | Com evidência | Representação textual, modelo e estratégia de avaliação. [Plano T2](planejamento-t2.md). |
| 3.10 | Colega adversário e endereço do alvo | Pendente | O TP5 registrou ausência de par designado e de autorização escrita. [Registro de escopo](../pentest/resposta-colega.md). |
| 3.11 | Checklist de resolução dos alertas Medium e High | Com evidência | Reteste passivo do TP3 sem alertas Medium ou High no escopo auditado. [Checklist e reteste](security/tp3-auditoria-final.md). |
| 3.12 | `/docs` acessível e contratos dos endpoints atualizados | Com evidência | Abri o Swagger no Chromium com a API 2.1.0 em Uvicorn local. `/docs` e `/openapi.json` retornaram HTTP 200. Conferi as entradas, os esquemas de resposta 200 e a exigência de JWT nas seis operações, incluindo classificação e FAQ. A verificação usou um banco SQLite temporário. [Captura do Swagger](evidencias-assessment/swagger.png), [registro dos contratos](evidencias-assessment/openapi-verificacao.json). |

## 4. Classificador, agente e avaliação parcial de segurança

| Item | Critério | Situação | Evidência ou lacuna |
| --- | --- | --- | --- |
| 4.01 | TF-IDF, estimador e GridSearchCV | Com evidência | Pipeline de classificação e busca de hiperparâmetros. [Notebook de classificação](../notebooks/03_classificacao_ecomshield.ipynb). |
| 4.02 | Matriz de confusão, F1 por classe e ROC-AUC | Com evidência | Métricas e interpretação no teste reservado. [Notebook de classificação](../notebooks/03_classificacao_ecomshield.ipynb). |
| 4.03 | Comparação com baseline e interpretação | Com evidência | Baseline da classe mais frequente e comparação com o classificador treinado. [Notebook de classificação](../notebooks/03_classificacao_ecomshield.ipynb). |
| 4.04 | `POST /classify` autenticado com intenção e probabilidade | Com evidência | Rota protegida e contrato verificado em teste local. [Rota](../app/api/routes/classify.py), [testes](../tests/test_security.py). |
| 4.05 | Modelo serializado carregado na inicialização | Com evidência | Artefato versionado e teste de carregamento no ciclo de vida da API. [Artefato](../artifacts/intent-classifier.joblib), [testes](../tests/test_security.py). |
| 4.06 | Agent, Runner e ferramenta para `/classify` | Com evidência | Integração no agente e chamadas registradas. [Agente](../scripts/agente_atendimento.py), [demonstração](evidencias-tp5/agente-persistencia.md). |
| 4.07 | Três turnos com intenções distintas e respostas | Com evidência | Demonstrei uma sessão com Gemini em que o agente classificou três intenções distintas, chamou a FAQ e respondeu a cada pedido. [Demonstração de três turnos](evidencias-assessment/agente-tres-turnos.md). |
| 4.08 | Dois casos adversariais de JWT com evidência em jwt_tool | Pendente | Há testes defensivos de JWT na API própria. A evidência específica da ferramenta ficou pendente. [Testes](../tests/test_security.py). |
| 4.09 | Reconhecimento ativo documentado com Kiterunner e Nmap | Pendente | O inventário local documenta a API própria. Falta a evidência do reconhecimento no escopo adversarial. [Plano T2](planejamento-t2.md). |
| 4.10 | BOLA, BFLA, IDOR e fuzzing documentados | Parcial | Há evidência defensiva de autorização por objeto e validação. Cobertura adversarial e evidência das ferramentas indicadas seguem pendentes. [Testes](../tests/test_security.py), [relatório de segurança](../pentest/relatorio-final.md). |
| 4.11 | Log parcial com método, respostas e evidências | Parcial | O registro histórico descreve a avaliação defensiva do E-ComShield. A consolidação dessas evidências para a entrega está pendente. |
| 4.12 | Avaliação preliminar com hipóteses fundamentadas | Com evidência | Relacionei as hipóteses do TP4 aos trechos de código e aos achados registrados no TP5 para a API própria. [Avaliação preliminar da API própria](#avaliação-preliminar-da-api-própria). |

## 5. Demonstração final e relatório de segurança

| Item | Critério | Situação | Evidência ou lacuna |
| --- | --- | --- | --- |
| 5.01 | SQLiteSession persiste após reinício | Com evidência | Processos distintos reabriram a mesma sessão. Uma segunda sessão verificou isolamento. [Demonstração de persistência](evidencias-tp5/agente-persistencia.md). |
| 5.02 | Ferramenta adicional tipada com Pydantic e chamada pelo agente | Com evidência | A ferramenta de FAQ foi chamada e seu retorno orientou a resposta. [Demonstração de persistência](evidencias-tp5/agente-persistencia.md). |
| 5.03 | Classificação, resposta e recuperação de contexto entre turnos | Com evidência | A sessão retomou o pedido sintético após reiniciar e classificou a nova intenção. [Demonstração de persistência](evidencias-tp5/agente-persistencia.md). |
| 5.04 | Comparação do padrão com as opções de controle do ciclo | Com evidência | Registros com modo padrão, parada na primeira ferramenta e escolha forçada. [Controle de ciclo](evidencias-tp5/agente-controle-ciclo.md). |
| 5.05 | Evidência SQLmap em endpoint identificado no TP4 | Parcial | O exercício com SQLmap pertence ao laboratório complementar. Falta comprovação para o alvo previsto no critério ou aceite de equivalência. [Relatório de segurança](../pentest/relatorio-final.md). |
| 5.06 | Evidência de injeção NoSQL ou GraphQL | Pendente | O relatório registra a lacuna. A cobertura depende da superfície avaliada e da evidência correspondente. [Relatório de segurança](../pentest/relatorio-final.md). |
| 5.07 | Evidência de XSS refletido com Burp Intruder | Pendente | O relatório registra controles defensivos da API própria e ausência da evidência específica do critério. [Relatório de segurança](../pentest/relatorio-final.md). |
| 5.08 | Cinco categorias OWASP API Top 10 e evidência SSRF/XXE via Collaborator | Parcial | O relatório mapeia categorias da API própria, com achados, verificações e itens inaplicáveis. Falta a evidência fora de banda exigida para a cobertura adversarial. [Mapa OWASP](security/owasp-api-top10.md), [relatório](../pentest/relatorio-final.md). |
| 5.09 | Endpoint, prova funcional, pontuação e vetor CVSS por achado | Parcial | Os quatro achados da API própria têm evidência de revisão de código e CVSS. A prova funcional por achado exigida pelo critério permanece por comprovar. [Relatório de segurança](../pentest/relatorio-final.md). |
| 5.10 | Sumário, metodologia, achados, verificações sem achados e conclusão | Com evidência | Seções presentes no relatório, com limites por alvo. [Relatório de segurança](../pentest/relatorio-final.md). |
| 5.11 | Mitigação técnica específica por vulnerabilidade | Com evidência | Propostas ligadas aos quatro achados da API própria. [Relatório de segurança](../pentest/relatorio-final.md), [análise técnica](../pentest/resposta-colega.md). |
| 5.12 | Achados recebidos do colega e causa raiz | Pendente | Nenhum relatório externo foi recebido. Há análise de causa raiz dos achados próprios. [Registro e análise](../pentest/resposta-colega.md). |
| 5.13 | Correção técnica para cada achado reportado pelo colega | Pendente | Há propostas para os achados próprios. A cobertura deste critério depende do relatório externo ou de aceite de equivalência. [Análise técnica](../pentest/resposta-colega.md). |
| 5.14 | Lições aprendidas ligadas aos conceitos da disciplina | Com evidência | O relatório relaciona achados a controles e decisões de desenvolvimento. [Lições aprendidas](../pentest/relatorio-final.md). |
| 5.15 | Mudanças no desenvolvimento que preveniriam os problemas | Com evidência | O relatório descreve medidas preventivas ligadas aos achados da API própria. [Lições aprendidas](../pentest/relatorio-final.md). |

## Avaliação preliminar da API própria

No TP4, levantei três hipóteses a partir da revisão defensiva da API do E-ComShield. A revisão do TP5 detalhou as condições observadas no código. O impacto em produção permanece condicionado ao ambiente, à configuração e ao uso do sistema.

| Hipótese do TP4 | Evidência e desdobramento no TP5 |
| --- | --- |
| A autenticação permite identificar o usuário, mas a API pode consumir recursos sem uma quota por conta. | As rotas de inferência e gravação autenticam o solicitante sem aplicar uma quota por usuário. O TP5 registrou essa lacuna como ACH-01. [Classificação](../app/api/routes/classify.py), [predição](../app/api/routes/predict.py), [relatório](../pentest/relatorio-final.md). |
| O limite de login pode ter efeito diferente quando a API roda em mais de um processo. | O contador de tentativas fica na memória do processo. Os testes locais demonstram a janela e o bloqueio em um processo. O TP5 documentou o limite desse desenho em ACH-02. [Implementação](../app/api/routes/auth.py), [testes](../tests/test_security.py), [relatório](../pentest/relatorio-final.md). |
| A segurança da inicialização depende da integridade do modelo serializado. | A API carrega o artefato local na inicialização sem verificar sua integridade criptográfica. O TP5 registrou essa condição em ACH-04, com impacto condicionado à possibilidade de alterar o arquivo. [Inicialização](../app/main.py), [relatório](../pentest/relatorio-final.md). |

## Entrega final

Preparei o PDF da entrega com os resultados, os links para as evidências e as pendências por escopo. Também organizei os slides e a sequência da demonstração, com registros de persistência, controle do ciclo e três intenções em uma conversa. A gravação, a postagem no Moodle e a apresentação ao vivo ainda estão pendentes. O relatório do TP5 também registra lacunas de evidência sobre atribuição indevida de campos e condições de corrida.
