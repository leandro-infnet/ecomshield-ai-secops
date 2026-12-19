# 🛡️ E-ComShield — TP5

API demonstrativa de atendimento que classifica 27 intenções de textos em inglês. `POST /classify` exige um JSON Web Token (JWT) válido e retorna a intenção e a probabilidade estimadas pelo pipeline treinado. O agente usa o OpenAI Agents SDK com Gemini e consulta a API como ferramenta de triagem.

## 📚 Percurso de leitura

- [Agente de atendimento](scripts/agente_atendimento.py), [rota de FAQ](app/api/routes/faq.py), [notebook de classificação](notebooks/03_classificacao_ecomshield.ipynb) e [pipeline serializado](artifacts/intent-classifier.joblib)
- [Evidência de persistência e isolamento do agente](docs/evidencias-tp5/agente-persistencia.md) e [comparação de controle de ciclo](docs/evidencias-tp5/agente-controle-ciclo.md)
- [Relatório técnico de avaliação defensiva](pentest/relatorio-final.md), [log de pentest da API própria](pentest/log-pentest.md), [resposta técnica às vulnerabilidades](pentest/resposta-colega.md) e [saída da suíte pytest](pentest/evidencias/pytest-assessment.txt)
- [Cobertura da rubrica do Assessment, critério a critério](docs/assessment-cobertura.md)
- [Fluxo de dados](docs/architecture/dfd.md), [ameaças](docs/security/stride.md), [glossário](docs/glossario.md) e [changelog](CHANGELOG.md)

### Histórico

- [Consolidação do TP3 e matriz da rubrica](docs/tp3-relatorio.md): exercícios 1–5 com evidências e planejamento técnico do exercício 6 concluído; colega adversário e confirmação de acesso ainda pendentes.
- [Resumo técnico do TP2](docs/tp2-relatorio.md)
- [Relatório de EDA](docs/eda/tp2.md) e [notebook executado](notebooks/01_eda_ecomshield.ipynb)
- [Regressão do TP3: resultados e reprodução](docs/eda/tp3-regressao.md) e [notebook executado](notebooks/02_regressao_ecomshield.ipynb)
- [Pergunta de classificação e distribuição das 27 intenções](docs/classificacao-tp3.md)
- [Planejamento T2: modelo, atributos, avaliação e acordo adversarial pendente](docs/planejamento-t2.md)
- [Mapa OWASP API Top 10](docs/security/owasp-api-top10.md) e [findings ZAP](docs/security/zap-findings.md)
- [Auditoria final do TP3 e reprodução do ambiente sintético](docs/security/tp3-auditoria-final.md)
- [CI do TP3: workflow, validação e proteção de main](docs/security/tp3-ci.md) e [evidências remotas de bloqueio e recuperação](docs/ci/index.md)

## 🚀 Início rápido

Requer Python 3.12+; o ambiente verificado usa Python 3.14.4. As versões de NumPy e SciPy fixadas em `requirements.txt` exigem pelo menos Python 3.12. Para reproduzir a EDA, obtenha o dataset Bitext em `data/raw/bitext_intent.csv`. O dataset é ignorado pelo Git; consulte a [fonte oficial](https://huggingface.co/datasets/bitext/Bitext-customer-support-llm-chatbot-training-dataset). Da raiz do repositório:

```bash
python -m venv venv
venv/bin/python -m pip install -r requirements.txt
```

Configure um `.env` local, ignorado pelo Git, com valores próprios. `SECRET_KEY` precisa ter pelo menos 32 caracteres. `BOOTSTRAP_USERNAME` e `BOOTSTRAP_PASSWORD` criam um usuário inicial somente se ele ainda não existir; alterar a senha depois exige procedimento de gestão de usuários ainda não implementado.

```env
SECRET_KEY=troque-por-uma-chave-aleatoria-com-ao-menos-32-caracteres
ACCESS_TOKEN_EXPIRE_MINUTES=30
DATABASE_URL=sqlite:///./data/processed/ecomshield.db
BOOTSTRAP_USERNAME=usuario_local
BOOTSTRAP_PASSWORD=senha-local-escolhida-pelo-operador
CORS_ORIGINS=http://127.0.0.1:3000
```

```bash
venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-proxy-headers
```

`GET /health` retorna `status: ok`. `POST /auth/token` recebe formulário `username` e `password` e devolve JWT válido por 30 minutos por padrão. O formulário também aceita `grant_type` com valor `password`, `scope`, `client_id` e `client_secret` por compatibilidade com OAuth2. A autenticação usa usuário e senha. Campos desconhecidos retornam 422.

Em `/docs`, autentique-se e execute `POST /classify` com `{"texto_cliente": "I want to track my order."}`. A resposta traz `intencao_prevista` e `probabilidade`, sem persistir a mensagem. A rota remove espaços nas extremidades e exige de 5 a 100 caracteres. Entradas inválidas recebem 422. A API carrega o artefato local confiável na inicialização, sem precisar do CSV para servir requisições.

`POST /predict` registra predições demonstrativas com intenção fixa. `GET /predictions/{id}` retorna o registro do dono autenticado ou 404. `GET /faq/{categoria}` devolve orientações demonstrativas para uma categoria fechada (`entrega`, `reembolso`, `cancelamento`, `pagamento`, `conta` ou `atendimento`). As quatro rotas protegidas exigem `Authorization: Bearer <token>`.

### Agente de atendimento

Com a API em execução, defina `GEMINI_API_KEY` no `.env` local e atribua a `ECOMSHIELD_JWT` o `access_token` obtido em `/auth/token`. O modelo padrão é `gemini-3.1-flash-lite`. O agente usa `SQLiteSession` em arquivo (padrão `data/sessoes/atendimento.db`, permissão `0600`), possui as ferramentas `classificar_intencao` e `consultar_faq` (entrada Pydantic via `requests`) e aceita controle do ciclo por `--cenario`:

```bash
# Persistência entre processos com o mesmo ID de sessão
venv/bin/python -m scripts.agente_atendimento --sessao cliente-A --mensagem "I want to track my synthetic order SYN-402."
venv/bin/python -m scripts.agente_atendimento --sessao cliente-A --mensagem "Can I get a refund for that same order?"

# Comparação de comportamento (padrao, stop_first, forcar)
venv/bin/python -m scripts.agente_atendimento --sessao cen-stop --cenario stop_first --mensagem "I want to track my order."
venv/bin/python -m scripts.agente_atendimento --sessao cen-forcar --cenario forcar --ferramenta consultar_faq --mensagem "I want to track my order."
```

Use `--demo` para enviar as três mensagens sintéticas padrão ou omita `--mensagem`/`--demo` para modo interativo. Use dados sintéticos, pois mensagens e histórico são enviados ao Gemini. O banco de sessões em `data/sessoes/` é ignorado pelo Git. O JWT fica no contexto local das ferramentas; se expirar, obtenha outro em `/auth/token`.

### Reproduzir o treinamento

Coloque o CSV em `data/raw/bitext_intent.csv` e execute o [notebook](notebooks/03_classificacao_ecomshield.ipynb) da raiz ou da pasta `notebooks/` com o kernel do ambiente virtual. Ele produz as tabelas de avaliação, a matriz de confusão e `artifacts/intent-classifier.joblib`.

## 🔒 Segurança e limites

A API valida assinatura HS256, expiração e sujeito do JWT contra usuário existente. Senhas são armazenadas com PBKDF2-HMAC-SHA256 e salt aleatório. A consulta de predição filtra `id` e `owner_id` com SQLModel; o dono vem da identidade validada. Os modelos de entrada de `/auth/token` e `/predict` usam Pydantic `extra='forbid'` e rejeitam campos extras com 422. `/predict` também rejeita tipos não textuais e entradas fora dos limites. Respostas incluem HSTS, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff` e CSP. CORS aceita apenas as origens em `CORS_ORIGINS`; vazio significa nenhuma origem permitida ao navegador.

`/auth/token` aceita **cinco tentativas por IP de conexão a cada 60 segundos**; a sexta recebe 429 e `Retry-After`. A janela curta dificulta tentativas rápidas de senha em uma instância local sem impor bloqueio permanente. O comando local usa `--no-proxy-headers` para que o Uvicorn preserve o IP da conexão, mesmo quando o cliente envia `X-Forwarded-For`. Sem essa opção, o Uvicorn confia por padrão em headers enviados por clientes loopback, permitindo contornar o limite ao variar o IP declarado. Atrás de um proxy real, será necessário configurar explicitamente os proxies confiáveis e a sanitização desses headers. O contador é em memória por processo e não serve como controle distribuído em múltiplas réplicas; requer armazenamento compartilhado e controles de infraestrutura em produção. HSTS só tem efeito em HTTPS; o servidor local HTTP é demonstrativo. `/docs` e `/redoc` usam CSP com nonce por resposta e assets do jsDelivr em versões fixadas com integridade SRI. As respostas da API usam política mais restritiva; veja as [correções e evidências da auditoria final](docs/security/tp3-auditoria-final.md).

O SQLite local é demonstrativo. Migrações, recuperação de conta, rotação de chave, TLS na própria aplicação e monitoramento de abuso estão fora do escopo atual. `/predict` armazena textos no banco local. O classificador foi avaliado em inglês e nas 27 intenções do Bitext. A probabilidade retornada é a estimativa da regressão logística, sem validação de calibração.

### Reproduzir as verificações locais de segurança

Os registros de [pentest da API própria](pentest/log-pentest.md) usam um ambiente isolado em loopback, com banco SQLite temporário e as contas sintéticas `alice` e `bob`. Em um terminal, na raiz:

```bash
PYTHONPATH=. venv/bin/python scripts/ambiente_pentest.py --porta 18081
```

Em outro terminal, com a API no ar, informe em `--ambiente` o caminho do `ambiente.json` exibido pelo comando anterior:

```bash
venv/bin/python scripts/verificacao_autorizacao_local.py --ambiente <caminho>/ambiente.json  # BOLA, BFLA e parâmetros malformados
venv/bin/python scripts/poc_achados_locais.py quota-e-jwt --ambiente <caminho>/ambiente.json  # ACH-01 e ACH-03
```

O ACH-02 usa as fases `limite-antes` e `limite-depois`, com um reinício do processo entre elas. Os scripts recusam endereços fora de loopback. Nmap, Kiterunner e SQLmap são ferramentas externas; os comandos usados estão no log. O arquivo `ambiente.json` guarda credenciais sintéticas geradas na execução e não deve ser publicado.

### Gerar um ZIP auxiliar do projeto

```bash
venv/bin/python -m pip install PyMuPDF==1.26.7
venv/bin/python scripts/empacotar_entrega.py --listar
venv/bin/python scripts/empacotar_entrega.py --pdf nome_sobrenome_PB.PDF --saida ../nome_sobrenome_PB.zip
```

O script verifica o inventário do Git, recusa links simbólicos e aplica as exclusões locais também aos arquivos já versionados. Para incluir o PDF, exige a leitura do texto com PyMuPDF e recusa anexos e referências locais no documento. A conferência do ZIP compara as entradas gravadas com os bytes já verificados. O dataset em `data/raw/` fica fora do pacote e pode ser obtido pela fonte indicada neste README.

## ✅ Verificação

```bash
venv/bin/python -m pytest tests/ -v
```

A suíte usa SQLite temporário, dados sintéticos e desabilita o carregamento de `.env`. Exercita autenticação, isolamento por proprietário, validação de entradas, controles HTTP, rota `/faq/{categoria}`, carregamento do pipeline, persistência/isolamento em `SQLiteSession`, chamada Pydantic de `consultar_faq` e os modos `stop_on_first_tool` e `tool_choice` com provedor simulado (75 testes aprovados).

## Referências

O relatório, as referências e o log parcial do TP4 podem ser consultados no histórico do Git, no commit `1bd8ba1`. Para ler os documentos, use `git show 1bd8ba1:docs/tp4-relatorio.md` e `git show 1bd8ba1:pentest/log_parcial.md`.
