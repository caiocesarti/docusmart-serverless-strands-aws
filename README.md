# DocuSmart — Triagem Inteligente de Sinistros com Strands Agents & AWS Serverless

<p align="center">
  <img src="docs/assets/hero.webp" alt="DocuSmart — Hackathon Escola da Nuvem & AWS" width="100%">
</p>

![AWS SAM](https://img.shields.io/badge/AWS_SAM-Serverless-FF9900?logo=amazonaws)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python)
![Strands Agents](https://img.shields.io/badge/Strands_Agents-SDK-232F3E)
![Amazon Bedrock](https://img.shields.io/badge/Amazon_Bedrock-Nova_Lite-00A88F)
![Streamlit](https://img.shields.io/badge/Frontend-Streamlit-FF4B4B?logo=streamlit)
![License](https://img.shields.io/badge/License-MIT-green)

> **Micro-pipeline serverless de triagem automatizada de documentos de sinistro** usando **Amazon Strands Agents SDK**, **Amazon Textract**, **Amazon Bedrock (Nova Lite)** e **AWS SAM**, originado no Hackathon Escola da Nuvem (EDN) e refatorado com boas práticas de segurança, testabilidade e engenharia AWS.

---

## Demo

Veja o fluxo completo em execução (upload do documento, OCR via Textract, classificação/extração pelo agente Strands e persistência no DynamoDB):

https://github.com/user-attachments/assets/955c94b7-c6cd-4ada-891d-d635eaf04e78

---

## O Problema e a Solução

Na operação de seguradoras, analistas recebem diariamente PDFs e imagens heterogêneas (Boletins de Ocorrência, Laudos Médicos, Notas Fiscais, RG, CRLV) e precisam ler, classificar e transcrever manualmente cada documento para o sistema.

O **DocuSmart** automatiza essa triagem usando um **agente autônomo com Strands Agents SDK** rodando em AWS Lambda:

1. O documento é enviado ao **Amazon S3**.
2. A API `POST /analisar-sinistro` aciona a Lambda do agente, que coordena duas ferramentas (`@tool`):
   - `extrair_texto_do_documento`: executa OCR via **Amazon Textract** (API síncrona para imagens e assíncrona paginada para PDFs multipágina).
   - `salvar_resultado_dynamodb`: gera `id` (UUID v4) e `processado_em` (UTC ISO-8601) de forma determinística, converte valores numéricos para `Decimal` e grava no **Amazon DynamoDB**.
3. O **Amazon Bedrock (Nova Lite)** classifica o documento, extrai campos relevantes (`data`, `valor`, `local`, `envolvidos`) e gera um resumo objetivo de 2 frases.
4. O parecer pode ser consultado posteriormente via `GET /sinistro/{id}` ou pelo portal em **Streamlit**.

---

## Arquitetura Implementada

O diagrama abaixo reflete **exatamente** os recursos provisionados por [template.yaml](template.yaml):

```mermaid
flowchart LR
    User["Analista (Streamlit / curl)"]

    subgraph AWS["AWS Cloud (us-east-1)"]
        S3["Amazon S3<br/>(SSE-S3 + TLS Only + Versionamento)"]
        APIGW["API Gateway<br/>HTTP API ($default)"]

        subgraph L1["Lambda: docusmart-analisar (Python 3.12)"]
            Agent["Strands Agent<br/>(Bedrock Nova Lite)"]
        end

        L2["Lambda: docusmart-consultar<br/>(Python 3.12)"]
        Textract["Amazon Textract<br/>(Sync / Async OCR)"]
        Bedrock["Amazon Bedrock<br/>(us.amazon.nova-lite-v1:0)"]
        DDB["Amazon DynamoDB<br/>(On-Demand + PITR)"]
        CW["CloudWatch Logs<br/>(JSON · Retenção 14d)"]
    end

    User -- "1. Upload" --> S3
    User -- "2. POST /analisar-sinistro" --> APIGW
    User -- "3. GET /sinistro/{id}" --> APIGW

    APIGW --> L1
    APIGW --> L2

    Agent -- "Tool 1: OCR" --> Textract
    Textract -- "s3:GetObject" --> S3
    Agent -- "InvokeModel" --> Bedrock
    Agent -- "Tool 2: PutItem" --> DDB
    L2 -- "GetItem" --> DDB

    L1 -.-> CW
    L2 -.-> CW
```

---

## Stack Tecnológica

| Camada | Tecnologia | Papel no Projeto |
|---|---|---|
| **Orquestração IA** | Amazon Strands Agents SDK (`strands-agents`) | Definição do agente e execução de `@tool` via Lambda Layer |
| **LLM** | Amazon Bedrock (`us.amazon.nova-lite-v1:0`) | Classificação, extração estruturada e resumo |
| **OCR** | Amazon Textract | Extração de texto em imagens (`detect_document_text`) e PDFs (`start_document_text_detection`) |
| **Compute & API** | AWS Lambda (Python 3.12) + API Gateway HTTP API v2 | Endpoints serverless `POST /analisar-sinistro` e `GET /sinistro/{id}` |
| **Armazenamento** | Amazon S3 + Amazon DynamoDB | Documentos originais (S3) e pareceres estruturados (DynamoDB On-Demand + PITR) |
| **IaC** | AWS SAM (`template.yaml`) | Provisionamento reproduzível parametrizado por ambiente (`dev`, `staging`, `prod`) |
| **Interface Web** | Streamlit (`frontend/app.py`) | Upload em lote, visualização de pareceres e consulta por protocolo |
| **Qualidade & CI** | GitHub Actions, Ruff, Pytest, `cfn-lint` | Lint/SAST, formatação, testes unitários offline com mocks e validação de template CloudFormation/SAM |

---

## Boas Práticas Aplicadas

Mesmo sendo um laboratório propositalmente enxuto, o projeto aplica controles de engenharia de produção:

- **IAM Least Privilege:** zero policies `*FullAccess` no [template.yaml](template.yaml) — cada Lambda tem escopo restrito apenas às ações e ARNs necessários (`s3:GetObject` no bucket do projeto, `dynamodb:PutItem`/`GetItem` na tabela específica e `bedrock:InvokeModel*` restrito aos modelos Nova).
- **Segurança de Transporte e Entrada:** bucket S3 com bloqueio total de acesso público, política `Deny` para tráfego sem TLS (`aws:SecureTransport: false`), validação de bucket autorizado, whitelist de extensões (`.pdf`, `.png`, `.jpg`, `.jpeg`), proteção contra path traversal e escape HTML (`html.escape`) no Streamlit contra XSS.
- **Resiliência e Determinismo nas Lambdas:** reuso de clientes `boto3` em warm starts, polling do Textract com limite de tentativas e propagação clara de falhas, conversão `float → Decimal` para DynamoDB, geração de `id` e `processado_em` (UTC ISO-8601) no servidor (não delegado ao LLM) e logging JSON estruturado nativo.
- **FinOps e Operação:** `LogGroup` explícito no CloudWatch com retenção de 14 dias, versionamento S3 com expiração de versões antigas em 30 dias e dimensionamento distinto entre a Lambda de IA (`512 MB / 29s`) e a de consulta (`256 MB / 10s`).
- **CI Real e Offline:** pipeline automatizado em [.github/workflows/ci.yml](.github/workflows/ci.yml) executando `ruff check` (incluindo regras de segurança `S`/Bandit), `ruff format --check`, `pytest` (100% mockado, sem credenciais AWS) e `cfn-lint template.yaml`.

---

## Decisões Arquiteturais e Caminho para Produção (Trade-offs)

Este repositório foi mantido **intencionalmente simples** para facilitar deploy, leitura de código e avaliação técnica em poucos minutos. Em um cenário corporativo de alto volume, os principais trade-offs já mapeados seriam evoluídos assim:

| Decisão no Lab (Atual) | Motivação | Evolução para Produção (Referência) |
|---|---|---|
| **Processamento síncrono** (`Timeout: 29s`) | Simplicidade de teste ponta a ponta via `curl` e Streamlit | **Fluxo assíncrono** (`POST` retorna `202 Accepted` + `jobId`, fila **SQS + DLQ**, Lambda Worker e status machine no DynamoDB) para eliminar o limite rígido de 30s do API Gateway em PDFs longos |
| **Upload direto ao S3 no Streamlit** | Elimina endpoint extra no protótipo local | **S3 Presigned PUT URLs** geradas por API autenticada, removendo credenciais AWS do cliente |
| **HTTP API sem autenticação** | Facilita demonstração rápida em conta sandbox | **Amazon Cognito (JWT Authorizer)** com grupos por perfil + **AWS WAF** (rate limiting) + CORS restrito ao domínio do frontend |
| **Deploy manual com AWS SAM** | Baixa fricção e template legível em um arquivo | **Multi-stage CI/CD** com autenticação **OIDC** no GitHub Actions (sem access keys estáticas), **AWS X-Ray** e alarmes CloudWatch (erros, P99 e mensagens em DLQ) |

```mermaid
flowchart LR
    Client["Web App"] --> APIGW["API Gateway + Cognito JWT + WAF"]
    APIGW -- "POST /analisar (202 Accepted)" --> Intake["Lambda Intake"]
    Intake --> SQS["SQS + DLQ"]
    SQS --> Worker["Lambda Worker (Strands Agent)"]
    Worker --> DDB["DynamoDB (Status + TTL)"]
    Worker --> SNS["SNS / Webhook"]
    APIGW -- "GET /sinistro/{id}" --> Query["Lambda Consultar"]
    Query --> DDB
```

---

## Quick Start

### Pré-requisitos

- Conta AWS com o modelo **Amazon Nova Lite** (`us.amazon.nova-lite-v1:0`) habilitado no Amazon Bedrock (`us-east-1`).
- [AWS CLI](https://docs.aws.amazon.com/cli/) e [AWS SAM CLI](https://docs.aws.amazon.com/serverless-application-model/) configurados.
- Python **3.12+**.

> **Nota sobre região:** o ARN padrão do Lambda Layer do Strands Agents está publicado em `us-east-1`. Caso faça deploy em outra região, informe o parâmetro `StrandsLayerArn` correspondente.

### 1. Deploy da Infraestrutura (AWS SAM)

```bash
sam build
sam deploy --guided
```

Ao final do deploy, o SAM exibirá os três outputs prontos para uso:
- `ApiEndpoint`
- `DocumentosBucketName`
- `ResultadosTableName`

### 2. Testar a API via CLI

Envie um dos documentos fictícios de `docs/documentos-teste/` para o bucket criado e chame a API:

```bash
aws s3 cp docs/documentos-teste/documento_teste_sinistro_docusmart.pdf \
  s3://<DocumentosBucketName>/documento_teste_sinistro_docusmart.pdf

curl -X POST "<ApiEndpoint>/analisar-sinistro" \
  -H "Content-Type: application/json" \
  -d '{"bucket": "<DocumentosBucketName>", "key": "documento_teste_sinistro_docusmart.pdf"}'
```

Exemplo de retorno (`200 OK`):

```json
{
  "id": "7f3a91bc-8c42-4d91-a21e-5f8d9c0e1b23",
  "tipo_documento": "Boletim de Ocorrência",
  "resumo": "Colisão lateral envolvendo dois veículos na Avenida Paralela em Salvador, sem vítimas. Estimativa inicial de prejuízo de R$ 4.850,00 com reparo em oficina credenciada.",
  "campos_extraidos": {
    "data": "12/06/2026",
    "valor": "R$ 4.850,00",
    "local": "Avenida Paralela, Km 8, Salvador - BA",
    "envolvidos": ["João Carlos Almeida", "Maria Fernanda Souza"]
  },
  "processado_em": "2026-06-12T18:50:12.410293Z"
}
```

Consultar um parecer salvo pelo protocolo retornado:

```bash
curl "<ApiEndpoint>/sinistro/<ID_RETORNADO>"
```

### 3. Executar a Interface Web (Streamlit)

```bash
cd frontend
cp .env.example .env
# Preencha DOCUSMART_API_URL e DOCUSMART_S3_BUCKET com os outputs do `sam deploy`

pip install -r requirements.txt
streamlit run app.py
```

*(O upload local no Streamlit usa as credenciais configuradas no AWS CLI / ambiente local.)*

---

## Endpoints da API

| Método | Rota | Lambda | Descrição |
|---|---|---|---|
| `POST` | `/analisar-sinistro` | `docusmart-<env>-analisar` | Extrai texto (Textract), analisa via Strands Agent (Bedrock) e salva no DynamoDB |
| `GET` | `/sinistro/{id}` | `docusmart-<env>-consultar` | Recupera um parecer previamente salvo pelo protocolo (`id`) |

---

## Testes e Qualidade Local

Todos os testes rodam 100% offline usando mocks (não exigem credenciais AWS):

```bash
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows:     .venv\Scripts\Activate.ps1

pip install -r requirements.txt

# Lint, segurança (Bandit) e formatação
ruff check .
ruff format --check .

# Testes unitários
pytest -v

# Validação do template AWS SAM / CloudFormation
cfn-lint template.yaml
```

---

## Estrutura do Repositório

```text
├── .github/workflows/ci.yml              # CI: Ruff + Pytest + cfn-lint
├── docs/
│   ├── assets/hero.webp                  # Banner do projeto
│   └── documentos-teste/                 # PDFs e imagem fictícios para testes (sem PII real)
├── frontend/
│   ├── .streamlit/config.toml            # Tema e limite de upload (10 MB)
│   ├── .env.example                      # Variáveis necessárias para o portal Streamlit
│   ├── app.py                            # Interface web de triagem e consulta
│   └── requirements.txt                  # Dependências do frontend
├── src/
│   ├── lambda_analisar/                  # POST /analisar-sinistro (Strands Agent + Textract + DynamoDB)
│   └── lambda_consultar/                 # GET /sinistro/{id} (consulta DynamoDB)
├── tests/
│   ├── events/apigw_event.json           # Evento de exemplo API Gateway HTTP API v2
│   ├── test_lambda_analisar.py           # Testes unitários da Lambda de análise
│   └── test_lambda_consultar.py          # Testes unitários da Lambda de consulta
├── CHANGELOG.md                          # Histórico de versões
├── CONTRIBUTING.md                       # Guia de contribuição
├── LICENSE                               # Licença MIT
├── pyproject.toml                        # Configuração do Ruff e Pytest
├── requirements.txt                      # Dependências de desenvolvimento e CI
└── template.yaml                         # Infraestrutura como Código (AWS SAM)
```

---

## Licença

Distribuído sob a licença **MIT**. Consulte [LICENSE](LICENSE) para mais informações.
