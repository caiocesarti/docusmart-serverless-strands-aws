# DocuSmart — Análise Inteligente de Sinistros com IA Generativa

<p align="center">
  <img src="docs/assets/hero.webp" alt="DocuSmart Banner" width="100%">
</p>


![AWS](https://img.shields.io/badge/AWS-Serverless-FF9900?logo=amazonaws)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python)
![Strands](https://img.shields.io/badge/Strands_Agents-SDK-232F3E)
![Next.js](https://img.shields.io/badge/Next.js-15-000000?logo=nextdotjs)
![CDK](https://img.shields.io/badge/AWS_CDK-TypeScript-3178C6?logo=typescript)
![License](https://img.shields.io/badge/License-MIT-green)

> **Plataforma de triagem automatizada de documentos de sinistro** usando Amazon Strands Agents SDK, processamento assíncrono e arquitetura event-driven 100% serverless na AWS.

---

## 📋 Índice

- [Demo](#-demo)
- [Visão Geral](#-visão-geral)
- [Arquitetura](#-arquitetura)
  - [Protótipo (Hackathon)](#protótipo-atual)
  - [Arquitetura de Produção](#arquitetura-de-produção)
- [Stack Tecnológica](#-stack-tecnológica)
- [Segurança](#-segurança)
- [Processamento Assíncrono (Event-Driven)](#-processamento-assíncrono-event-driven)
- [Frontend — Next.js 15 + Amplify Hosting](#-frontend--nextjs-15--amplify-hosting)
- [CDN — CloudFront + Route 53](#-cdn--cloudfront--route-53)
- [Observabilidade](#-observabilidade)
- [Infraestrutura como Código — AWS CDK](#-infraestrutura-como-código--aws-cdk)
- [CI/CD — Pipeline Multi-Stage](#-cicd--pipeline-multi-stage)
- [Resiliência e Confiabilidade](#-resiliência-e-confiabilidade)
- [Otimização de Custos](#-otimização-de-custos)
- [Roadmap de Produção](#-roadmap-de-produção)
- [Quick Start (Protótipo)](#-quick-start-protótipo)
- [Endpoints da API](#-endpoints-da-api)
- [Troubleshooting](#-troubleshooting)
- [Como Contribuir](#-como-contribuir)
- [Licença](#-licença)

---

## 🎬 Demo

> Veja o DocuSmart em ação — upload de documento, análise por IA e resultado em tempo real:

https://github.com/user-attachments/assets/demo.mp4

https://github.com/user-attachments/assets/955c94b7-c6cd-4ada-891d-d635eaf04e78



<!-- 
  📌 COMO ADICIONAR O VÍDEO:
  
  Opção 1 (Recomendada) — Upload direto no GitHub:
    1. Vá em github.com/caiocesarti/docusmart-serverlees-strands-aws
    2. Clique em "Edit" no README.md pelo GitHub
    3. Arraste o vídeo .mp4 para a área de edição
    4. O GitHub gera automaticamente um link como:
       https://github.com/user-attachments/assets/abc123...
    5. Substitua a linha acima pelo link gerado
-->

---

## 🎯 Visão Geral

O DocuSmart automatiza a triagem de documentos de sinistro de seguro utilizando **agentes de IA autônomos**. Um agente Strands coordena a extração de texto (OCR), classificação, extração de campos e geração de resumo — tudo dentro de uma arquitetura 100% serverless.

### O que o sistema faz

1. Recebe um documento (PDF, imagem) via upload seguro
2. Um **agente Strands** orquestra automaticamente:
   - **Extração de texto** via Amazon Textract (OCR)
   - **Classificação** do tipo: Boletim de Ocorrência, Laudo Médico, Nota Fiscal, Documento de Identidade ou Outro
   - **Extração de campos** relevantes: data, valor, local, envolvidos
   - **Geração de resumo** em linguagem natural (2 frases)
   - **Persistência** do resultado no DynamoDB
3. Notifica o analista quando a análise é concluída
4. Retorna um JSON estruturado com a análise completa

### Diferencial Strands Agents SDK

O agente **decide sozinho a ordem de execução das ferramentas**. Em vez de codificar um fluxo rígido (`passo 1 → passo 2 → passo 3`), o código define:
- **O quê** o agente deve fazer (via `system_prompt`)
- **Como** ele pode fazer (via `tools`)
- O LLM decide a **ordem** e **coordena** tudo automaticamente

---

## 🏗 Arquitetura

### Protótipo Atual

O protótipo foi construído durante o Hacktoon EDN com foco em MVP funcional:

![Arquitetura do Protótipo](docs/assets/arquitetura_prototipo.png)

### Arquitetura de Produção

A evolução para produção adiciona **segurança**, **processamento assíncrono**, **observabilidade** e **resiliência**:

![Arquitetura de Produção](docs/assets/arquitetura_producao.png)

---

## 🧰 Stack Tecnológica

### Backend

| Serviço | Função | Configuração |
|---------|--------|--------------|
| **Amazon Bedrock** | LLM para classificação e resumo | Modelo: `us.amazon.nova-lite-v1:0` |
| **Strands Agents SDK** | Framework de agentes de IA | Layer Lambda ARN publicado |
| **AWS Lambda** | Compute serverless | Python 3.12, 512 MB, 60s timeout |
| **Amazon Textract** | OCR / extração de texto | `detect_document_text` + async |
| **API Gateway** | HTTP API REST | JWT Authorizer (Cognito) |
| **DynamoDB** | Armazenamento de resultados | On-demand, TTL habilitado |
| **S3** | Armazenamento de documentos | SSE-KMS, versioning, lifecycle |
| **SQS** | Fila de processamento assíncrono | Standard + DLQ |
| **SNS** | Notificações multi-canal | Email (SES) + Webhook |
| **Amazon Cognito** | Autenticação e autorização | User Pool + OAuth 2.0 + MFA |

### Frontend

| Tecnologia | Função |
|-----------|--------|
| **Next.js 15** (App Router) | Framework React com SSR/SSG |
| **React 19** | Biblioteca UI |
| **TypeScript** | Type-safety |
| **Shadcn/ui + Radix UI** | Componentes acessíveis |
| **Tailwind CSS v4** | Styling utility-first |
| **AWS Amplify Hosting** | Deploy com CI/CD nativo |
| **Amplify Auth** | Integração Cognito |

### Infraestrutura & DevOps

| Ferramenta | Função |
|-----------|--------|
| **AWS CDK (TypeScript)** | Infraestrutura como Código |
| **GitHub Actions** | CI/CD multi-stage |
| **AWS X-Ray** | Distributed tracing |
| **CloudWatch** | Logs, métricas, alarms, dashboards |
| **Lambda Powertools** | Logging estruturado, idempotência |
| **cdk-nag** | Compliance automática |

---

## 🔐 Segurança

### Amazon Cognito — Autenticação e Autorização

| Recurso | Configuração |
|---------|-------------|
| **User Pool** | MFA obrigatório (TOTP/SMS) para analistas |
| **App Client** | OAuth 2.0 / OIDC — Authorization Code Flow + PKCE |
| **Grupos** | `analistas`, `auditores`, `admins` — permissões granulares |
| **JWT Authorizer** | API Gateway valida tokens do Cognito em cada request |
| **Login Federado** | Suporte a Google / Microsoft Entra ID (opcional) |
| **Token Rotation** | Access token: 1h, Refresh token: 30d |

### IAM — Princípio do Menor Privilégio

Todas as policies `FullAccess` do protótipo são substituídas por **policies customizadas** com escopo mínimo:

```yaml
# ❌ Protótipo (inseguro)
- AmazonDynamoDBFullAccess
- AmazonS3ReadOnlyAccess
- AmazonBedrockFullAccess
- AmazonTextractFullAccess

# ✅ Produção (least-privilege)
- Statement:
    - Effect: Allow
      Action:
        - dynamodb:PutItem
        - dynamodb:GetItem
        - dynamodb:Query
      Resource: !GetAtt ResultadosTable.Arn

- Statement:
    - Effect: Allow
      Action:
        - s3:GetObject
      Resource: !Sub "${DocumentosBucket.Arn}/*"

- Statement:
    - Effect: Allow
      Action:
        - bedrock:InvokeModel
      Resource: "arn:aws:bedrock:us-east-1::foundation-model/us.amazon.nova-lite-v1:0"

- Statement:
    - Effect: Allow
      Action:
        - textract:DetectDocumentText
        - textract:StartDocumentTextDetection
        - textract:GetDocumentTextDetection
      Resource: "*"
```

### AWS WAF

| Regra | Configuração |
|-------|-------------|
| **Rate Limiting** | 100 requests/min por IP |
| **Geo-blocking** | Permitir apenas regiões de operação |
| **SQL Injection** | AWS Managed Rule — `AWSManagedRulesSQLiRuleSet` |
| **XSS Protection** | AWS Managed Rule — `AWSManagedRulesCommonRuleSet` |
| **Bot Control** | Bloquear scraping automatizado |

### Criptografia (Encryption)

| Recurso | Tipo | Mecanismo |
|---------|------|-----------|
| **S3** | At-rest | SSE-KMS com Customer Managed Key (CMK) |
| **DynamoDB** | At-rest | Encryption com CMK |
| **Lambda Env Vars** | At-rest | KMS encryption |
| **API Gateway** | In-transit | TLS 1.3 via CloudFront |
| **Credenciais** | Gestão | AWS Secrets Manager (não `.env`) |

### Validação de Input

- **JSON Schema** no API Gateway (OpenAPI 3.1) para validar payload antes da Lambda
- **Whitelist** de extensões: `.pdf`, `.png`, `.jpg`, `.jpeg`
- **Tamanho máximo**: 10 MB por arquivo
- **CORS** configurado com domínio específico (não `*`)
- **Sanitização** de nomes de arquivo no upload

---

## 📨 Processamento Assíncrono (Event-Driven)

### Problema do Protótipo

O fluxo atual é **síncrono**: o API Gateway espera a Lambda terminar o processamento com Textract + Bedrock, o que pode levar 30–60 segundos. Isso causa:
- Timeouts no API Gateway (limite de 29s)
- Experiência ruim para o usuário (tela travada)
- Sem retry automático em caso de falha

### Novo Fluxo Assíncrono

```
1. Frontend faz POST /analisar-sinistro
2. Lambda Intake valida o payload, enfileira na SQS e retorna 202 Accepted + jobId
3. Lambda Worker consome a SQS, executa o agente Strands
4. Resultado é salvo no DynamoDB com status CONCLUIDO
5. SNS notifica o analista (e-mail, webhook)
6. Frontend faz polling GET /sinistro/{jobId} até status = CONCLUIDO
```

### Componentes

| Componente | Função |
|-----------|--------|
| **SQS Standard Queue** | `processar-sinistro` — fila principal de processamento |
| **SQS Dead-Letter Queue** | `processar-sinistro-dlq` — documentos que falharam após 3 tentativas |
| **SNS Topic** | `sinistro-concluido` — notificação multi-canal |
| **SNS → SES** | E-mail ao analista quando análise é concluída |
| **SNS → Lambda** | Trigger para ações pós-processamento (auditoria, webhook) |

### Status Machine no DynamoDB

```json
{
  "id": "uuid-do-sinistro",
  "status": "RECEBIDO | PROCESSANDO | CONCLUIDO | ERRO",
  "tipo_documento": "Boletim de Ocorrência",
  "resumo": "...",
  "campos_extraidos": { "data": "...", "valor": "...", "local": "...", "envolvidos": ["..."] },
  "created_at": "2026-07-04T12:00:00Z",
  "updated_at": "2026-07-04T12:00:45Z",
  "processado_em": "2026-07-04T12:00:45Z",
  "ttl": 1756684800
}
```

- **TTL**: expiração automática de registros antigos para compliance LGPD
- **Status tracking**: frontend faz polling com UX de progresso real

---

## 🖥 Frontend — Next.js 15 + Amplify Hosting

### Por que migrar do Streamlit?

| Streamlit (protótipo) | Next.js 15 (produção) |
|----------------------|----------------------|
| Sem SEO | SSR/SSG com SEO completo |
| Sem controle de rotas | App Router com nested layouts |
| Sem PWA | Service Worker nativo |
| Recarrega a cada interação | SPA com React 19 |
| Deploy manual | Amplify Hosting com CI/CD |
| Sem autenticação nativa | Amplify Auth + Cognito |

### Páginas

```
/                     → Landing page com pitch do produto
/login                → Login via Cognito (Hosted UI ou customizado)
/dashboard            → Painel do analista (upload + histórico de sinistros)
/dashboard/[id]       → Detalhe de um sinistro processado
/admin                → Painel administrativo (métricas, usuários, CloudWatch embed)
```

### Upload Seguro com Presigned URLs

O frontend **não** terá credenciais AWS. O fluxo de upload é:

```
1. Frontend chama POST /upload-url (autenticado via Cognito)
2. Lambda gera uma S3 Presigned PUT URL (válida por 5 min)
3. Frontend faz PUT direto no S3 com o arquivo (sem passar pela Lambda)
4. Frontend chama POST /analisar-sinistro com { bucket, key }
```

### Deploy

- **AWS Amplify Hosting** com CI/CD nativo do GitHub
- Domínio customizado via Route 53 + ACM (SSL gratuito)
- **Preview environments** automáticos por Pull Request
- SSR via Lambda@Edge

---

## 🌐 CDN — CloudFront + Route 53

### Distribuição CloudFront

| Origin | Conteúdo | Cache |
|--------|---------|-------|
| **Amplify Hosting** | Frontend Next.js (SSR/SSG) | Managed por Amplify |
| **API Gateway** | API REST | `POST` sem cache / `GET` cache 300s |
| **S3** | Assets estáticos (imagens, ícones) | 1 ano com `immutable` |

### Benefícios

- **Latência global reduzida** via Edge Locations (200+ pontos de presença)
- **Custom domain**: `docusmart.com.br` com Route 53 + ACM
- **Headers de segurança**: HSTS, CSP, X-Frame-Options, X-Content-Type-Options
- **Proteção DDoS** via AWS Shield Standard (incluso, sem custo adicional)
- **TLS 1.3** end-to-end

### Cache Strategy

```
POST /analisar-sinistro  → sem cache (mutação)
POST /upload-url         → sem cache (presigned URL única)
GET  /sinistro/{id}      → cache 300s (resultado imutável após CONCLUIDO)
GET  /sinistros          → cache 60s (listagem)
Assets estáticos         → cache 1 ano (Cache-Control: public, max-age=31536000, immutable)
```

---

## 📊 Observabilidade

### AWS X-Ray — Distributed Tracing

- Tracing habilitado em **todas** as Lambdas e API Gateway
- **Service Map** visual mostrando latência: API → Lambda → Textract → Bedrock → DynamoDB
- Identificação de gargalos em tempo real

### Structured Logging com Lambda Powertools

Substituir `print()` por logging estruturado em JSON:

```python
from aws_lambda_powertools import Logger, Tracer, Metrics

logger = Logger(service="docusmart-analisar")
tracer = Tracer()
metrics = Metrics(namespace="DocuSmart")

@logger.inject_lambda_context(log_event=True)
@tracer.capture_lambda_handler
@metrics.log_metrics(capture_cold_start_metric=True)
def lambda_handler(event, context):
    logger.info("Processando sinistro", extra={"bucket": bucket, "key": key})
```

### CloudWatch Alarms

| Métrica | Threshold | Ação |
|---------|-----------|------|
| Lambda Errors | > 5 em 5 min | SNS → Slack / PagerDuty |
| Lambda Duration P99 | > 50s | SNS → equipe de engenharia |
| DLQ Messages Visible | > 0 | SNS → equipe (documento falhou) |
| API Gateway 5xx Rate | > 1% | SNS → equipe |
| API Gateway Throttling | > 0 | Revisar concurrency limits |
| SQS Age of Oldest Message | > 300s | SNS → equipe (processamento lento) |

### Dashboard Operacional

Dashboard CloudWatch com widgets:
- Invocações por Lambda (count/min)
- Taxa de erros (%)
- Latência P50 / P90 / P99
- DLQ depth
- Documentos processados por hora
- Custo acumulado do mês

---

## 🏗 Infraestrutura como Código — AWS CDK

### Por que CDK ao invés de SAM?

| SAM (protótipo) | CDK (produção) |
|-----------------|---------------|
| YAML verboso e propenso a erros | TypeScript com type-safety e autocomplete |
| Abstrações limitadas | Constructs L2/L3 com defaults seguros |
| Difícil testar | Testes unitários com `assertions` |
| Sem multi-stack | Multi-stack natural por domínio |
| Sem compliance automática | `cdk-nag` para validação de segurança |

### Estrutura de Stacks

```
infra/
├── bin/
│   └── docusmart.ts                  # Entry point do CDK app
├── lib/
│   ├── networking-stack.ts            # CloudFront, WAF, Route 53, ACM
│   ├── data-stack.ts                  # DynamoDB, S3, KMS keys
│   ├── auth-stack.ts                  # Cognito User Pool, App Client, Groups
│   ├── compute-stack.ts               # Lambdas, SQS, SNS, API Gateway
│   ├── observability-stack.ts         # X-Ray config, CloudWatch Alarms, Dashboards
│   └── frontend-stack.ts             # Amplify Hosting app
├── test/
│   ├── data-stack.test.ts
│   ├── compute-stack.test.ts
│   └── auth-stack.test.ts
├── cdk.json
└── package.json
```

### Compliance Automática com cdk-nag

```typescript
import { AwsSolutionsChecks } from 'cdk-nag';

const app = new cdk.App();
Aspects.of(app).add(new AwsSolutionsChecks({ verbose: true }));
```

Valida automaticamente:
- ✅ Encryption at-rest em todos os recursos
- ✅ Logging habilitado em API Gateway e S3
- ✅ IAM policies sem wildcards
- ✅ Lambda com DLQ configurada
- ✅ VPC endpoints quando aplicável

---

## 🚀 CI/CD — Pipeline Multi-Stage

### GitHub Actions Workflow

```
┌──────────┐     ┌──────────┐     ┌────────────────┐     ┌─────────────┐
│   PR     │────►│  Build   │────►│   Staging      │────►│ Production  │
│          │     │          │     │                │     │             │
│ Trigger: │     │ - Lint   │     │ - cdk deploy   │     │ - Approval  │
│ push/PR  │     │ - Types  │     │   staging env  │     │   manual    │
│          │     │ - Tests  │     │ - Integration  │     │ - cdk deploy│
│          │     │ - cdk    │     │   tests (API)  │     │   prod env  │
│          │     │   synth  │     │ - Smoke tests  │     │ - Canary    │
│          │     │ - cdk-nag│     │                │     │   tests     │
└──────────┘     └──────────┘     └────────────────┘     └─────────────┘
```

### Stages

| Stage | Trigger | O que roda |
|-------|---------|-----------|
| **Build** | Push / PR | Lint (`ruff`), type-check, unit tests (`pytest`), `cdk synth`, `cdk-nag` |
| **Staging** | Merge em `main` | `cdk deploy` no env staging, integration tests com API real |
| **Production** | Approval manual | `cdk deploy` no env prod, smoke tests, canary monitoring |

### Práticas de Segurança no CI/CD

| Prática | Ferramenta |
|---------|-----------|
| **OIDC Federation** | GitHub Actions autentica na AWS sem access keys estáticas |
| **SAST** | `bandit` (Python), `semgrep` |
| **Dependency Scanning** | `trivy`, Dependabot / Renovate |
| **Secret Scanning** | GitHub Secret Scanning + `gitleaks` |
| **Conventional Commits** | Semantic versioning automático |

---

## 🛡 Resiliência e Confiabilidade

### Dead-Letter Queue (DLQ)

- Toda Lambda assíncrona com **DLQ** configurada
- `maxReceiveCount: 3` — após 3 falhas, mensagem vai para DLQ
- CloudWatch Alarm quando mensagens aparecem na DLQ
- Lambda de reprocessamento para itens da DLQ (manual ou automático)

### Idempotência

Usar **Lambda Powertools Idempotency** para garantir que o mesmo documento não seja processado duas vezes:

```python
from aws_lambda_powertools.utilities.idempotency import (
    DynamoDBPersistenceLayer, idempotent
)

persistence_layer = DynamoDBPersistenceLayer(table_name="idempotency-table")

@idempotent(persistence_store=persistence_layer)
def processar_sinistro(bucket: str, key: str) -> dict:
    # Chave de idempotência = hash(bucket + key)
    # Se já processou, retorna resultado do cache
    ...
```

### Retry com Backoff Exponencial

- **SQS**: `visibilityTimeout` = 6x o timeout da Lambda Worker
- Retry automático com backoff exponencial nativo do SQS
- Após 3 falhas → DLQ

### Circuit Breaker (Bedrock)

- Se o Bedrock estiver com alta latência ou indisponível:
  1. Salvar documento com status `PENDENTE`
  2. Retornar à SQS com delay incremental
  3. Reprocessar quando o serviço voltar
- Monitoramento de latência do Bedrock via X-Ray

### Multi-Region (futuro)

| Recurso | Estratégia DR |
|---------|--------------|
| **DynamoDB** | Global Tables (multi-region active-active) |
| **S3** | Cross-Region Replication |
| **Route 53** | Failover routing policy |
| **Lambda** | Deploy em região secundária via CDK |

---

## 💰 Otimização de Custos

### Lambda

| Otimização | Benefício |
|-----------|-----------|
| **ARM64 (Graviton)** | Até 34% mais barato que x86_64 |
| **Power Tuning** | Encontrar o melhor ratio memória/custo |
| **Provisioned Concurrency** | Eliminar cold starts do Strands SDK |
| **Reserved Concurrency** | Proteger contra runaway costs |

### DynamoDB

| Otimização | Benefício |
|-----------|-----------|
| **On-demand** (atual) | Ideal para tráfego imprevisível |
| **Provisioned + Auto Scaling** | Mais barato quando tráfego estabilizar |
| **TTL** | Limpeza automática de registros antigos (LGPD) |

### S3

| Otimização | Benefício |
|-----------|-----------|
| **Intelligent-Tiering** | Otimização automática por padrão de acesso |
| **Lifecycle Rules** | Glacier Deep Archive após 90 dias |
| **Expiration** | Deletar após 7 anos (compliance) |

### Monitoramento de Custos

- **AWS Budgets** com alerta em 80% e 100% do threshold mensal
- **Cost Explorer tags**: `Project:DocuSmart`, `Environment:prod|staging`
- **Savings Plans** para uso previsível de Lambda
- **Cost Anomaly Detection** para detectar gastos inesperados

### Estimativa de Custos Mensal (1.000 documentos/mês)

| Serviço | Estimativa |
|---------|-----------|
| Lambda (3 funções) | ~$2.50 |
| API Gateway | ~$1.00 |
| DynamoDB (on-demand) | ~$1.25 |
| S3 (10 GB) | ~$0.23 |
| Textract | ~$1.50 |
| Bedrock (Nova Lite) | ~$5.00 |
| CloudFront | ~$1.00 |
| Cognito (1.000 MAU free tier) | $0.00 |
| SQS + SNS | ~$0.50 |
| CloudWatch + X-Ray | ~$2.00 |
| **Total estimado** | **~$15/mês** |

> 💡 Valores aproximados para a região `us-east-1`. O free tier da AWS cobre boa parte desses custos nos primeiros 12 meses.

---

## 📅 Roadmap de Produção

### Sprint 1 — Segurança (Semana 1-2)

- [ ] Criar Cognito User Pool com MFA
- [ ] Configurar JWT Authorizer no API Gateway
- [ ] Substituir IAM policies por least-privilege
- [ ] Configurar KMS CMK para S3 e DynamoDB
- [ ] Adicionar AWS WAF com rate limiting
- [ ] Implementar validação de input (JSON Schema)
- [ ] Configurar CORS com domínio específico

### Sprint 2 — Processamento Assíncrono (Semana 3-4)

- [ ] Criar SQS Queue + DLQ
- [ ] Refatorar Lambda para padrão Intake + Worker
- [ ] Implementar status machine no DynamoDB (RECEBIDO → PROCESSANDO → CONCLUIDO)
- [ ] Criar SNS Topic + subscription de e-mail
- [ ] Adicionar TTL no DynamoDB para compliance LGPD
- [ ] Implementar idempotência com Lambda Powertools
- [ ] Criar Lambda de presigned URL para upload seguro

### Sprint 3 — Frontend Next.js (Semana 5-6)

- [ ] Inicializar projeto Next.js 15 com App Router + TypeScript
- [ ] Configurar Amplify Auth (Cognito) com login/logout
- [ ] Implementar página de dashboard com upload e histórico
- [ ] Implementar página de detalhe do sinistro
- [ ] Configurar Amplify Hosting com CI/CD do GitHub
- [ ] Implementar upload com presigned URLs
- [ ] Adicionar polling de status com UX de progresso

### Sprint 4 — CDN + Observabilidade (Semana 7-8)

- [ ] Configurar CloudFront com origins (API + Frontend)
- [ ] Configurar Route 53 com domínio customizado + ACM
- [ ] Habilitar X-Ray em todas as Lambdas e API Gateway
- [ ] Migrar logging para Lambda Powertools (structured JSON)
- [ ] Criar CloudWatch Alarms para métricas críticas
- [ ] Criar CloudWatch Dashboard operacional
- [ ] Integrar alertas com Slack / PagerDuty

### Sprint 5 — CDK + CI/CD (Semana 9-10)

- [ ] Migrar template SAM para AWS CDK (TypeScript)
- [ ] Separar em multi-stack (networking, data, auth, compute, observability)
- [ ] Configurar cdk-nag com AwsSolutionsChecks
- [ ] Evoluir GitHub Actions para pipeline multi-stage
- [ ] Configurar OIDC Federation (sem access keys no CI)
- [ ] Adicionar SAST (`bandit`, `semgrep`) e dependency scanning (`trivy`)
- [ ] Configurar ambientes staging e production

---

## ⚡ Quick Start (Protótipo)

> Este é o tutorial original do hackathon para subir o protótipo rapidamente. Para a versão de produção, siga o [Roadmap de Produção](#-roadmap-de-produção).

### Pré-requisitos

- Conta AWS com acesso ao console
- AWS CLI configurado (opcional, para deploy via SAM)
- Modelo **Amazon Nova Lite** habilitado no Bedrock

### Etapa 1 — Criar o Bucket S3

1. Console AWS → **S3 → Create bucket**
2. Configure:

| Campo | Valor |
|-------|-------|
| Bucket name | `docusmart-sinistros` |
| AWS Region | `us-east-1` (N. Virginia) |
| Block all public access | ✅ Ativado |

3. Faça **Upload** dos arquivos da pasta `docs/documentos-teste/`

### Etapa 2 — Criar a Tabela DynamoDB

1. Console AWS → **DynamoDB → Create table**
2. Configure:

| Campo | Valor |
|-------|-------|
| Table name | `sinistros-resultados` |
| Partition key | `id` (String) |
| Read/write capacity | **On-demand** |

### Etapa 3 — Habilitar o Modelo no Bedrock

1. Console AWS → **Amazon Bedrock → Model access**
2. Habilite o modelo **Amazon Nova Lite** (`us.amazon.nova-lite-v1:0`)

> ⚠️ Sem esse passo, o agente Strands retornará erro de acesso negado.

### Etapa 4 — Criar a Lambda Principal (`docusmart-analisar`)

1. Console AWS → **Lambda → Create function**

| Campo | Valor |
|-------|-------|
| Function name | `docusmart-analisar` |
| Runtime | **Python 3.12** |
| Architecture | **x86_64** |
| Memory | **512 MB** |
| Timeout | **1 min** |

2. **Adicionar Layer do Strands** (ARN):

```
arn:aws:lambda:us-east-1:856699698935:layer:strands-agents-py3_12-x86_64:2
```

3. **Variáveis de ambiente**:

| Key | Value |
|-----|-------|
| `AWS_REGION_NAME` | `us-east-1` |
| `DYNAMO_TABLE_NAME` | `sinistros-resultados` |
| `DOCUMENTS_BUCKET` | `docusmart-sinistros` |

4. **Permissões IAM** — adicionar à execution role:

| Política | Motivo |
|----------|--------|
| `AmazonTextractFullAccess` | OCR |
| `AmazonDynamoDBFullAccess` | Ler/gravar resultados |
| `AmazonS3ReadOnlyAccess` | Ler documentos do S3 |
| `AmazonBedrockFullAccess` | Chamar Nova Lite via Bedrock |

5. Cole o código de `src/lambda_analisar/lambda_function.py` e clique em **Deploy**

### Etapa 5 — Criar a API Gateway

1. Console AWS → **API Gateway → Create API → HTTP API**
2. Integração: Lambda `docusmart-analisar`
3. Rota: `POST /analisar-sinistro`
4. Stage: `$default` (auto-deploy)

### Etapa 6 — Testar

```bash
curl -X POST https://SEU_ENDPOINT/analisar-sinistro \
  -H "Content-Type: application/json" \
  -d '{"bucket": "docusmart-sinistros", "key": "documento_teste_sinistro_docusmart.pdf"}'
```

Resposta esperada:
```json
{
  "id": "7f3a91bc-...",
  "tipo_documento": "Boletim de Ocorrência",
  "resumo": "Acidente de trânsito na Av. Paulista em 10/06/2025...",
  "campos_extraidos": {
    "data": "10/06/2025",
    "local": "Av. Paulista, 1000",
    "valor_prejuizo": "R$ 4.500,00",
    "envolvidos": ["João Silva", "Maria Souza"]
  },
  "processado_em": "2025-06-10T14:23:00Z"
}
```

### Etapa 7 — Bônus: Lambda de Consulta

1. Criar Lambda `docusmart-consultar` com código de `src/lambda_consultar/lambda_function.py`
2. Adicionar rota `GET /sinistro/{id}` no API Gateway
3. Testar: `curl https://SEU_ENDPOINT/sinistro/{id}`

### Deploy via AWS SAM (Opcional)

```bash
sam build
sam deploy --guided
```

> ⚠️ Certifique-se de usar a região `us-east-1` (ARN do Layer).

---

## 🗂 Estrutura do Repositório

```
├── README.md                              # Documentação principal
├── CONTRIBUTING.md                        # Guia de contribuição
├── LICENSE                                # MIT License
├── template.yaml                          # SAM template (protótipo)
├── requirements.txt                       # Dependências de teste
├── docs/
│   ├── documentos-teste/                  # Documentos PDF para teste
│   │   ├── documento_teste_sinistro_docusmart.pdf
│   │   ├── laudo_medico_sinistro.pdf
│   │   ├── nota_fiscal_servico_sinistro.pdf
│   │   ├── documento_identidade_rg.pdf
│   │   └── Certificado de Registro e Licenciamento de Veículo.pdf
│   └── referencia/                        # PDF do enunciado do Hacktoon
├── src/
│   ├── lambda_analisar/                   # Lambda POST /analisar-sinistro
│   │   ├── lambda_function.py
│   │   └── requirements.txt
│   └── lambda_consultar/                  # Lambda GET /sinistro/{id}
│       ├── lambda_function.py
│       └── requirements.txt
├── frontend/                              # Frontend Streamlit (protótipo)
│   ├── app.py
│   ├── requirements.txt
│   ├── .env.example
│   └── .streamlit/config.toml
├── tests/
│   ├── test_lambda_analisar.py
│   └── events/
└── .github/
    └── workflows/
        └── ci.yml                         # Pipeline CI básico
```

---

## 📄 Endpoints da API

| Método | Rota | Lambda | Descrição | Auth |
|--------|------|--------|-----------|------|
| `POST` | `/analisar-sinistro` | `docusmart-analisar` | Envia documento para análise | Cognito JWT |
| `GET` | `/sinistro/{id}` | `docusmart-consultar` | Consulta resultado por ID | Cognito JWT |
| `POST` | `/upload-url` | `docusmart-upload` | Gera presigned URL para upload no S3 | Cognito JWT |
| `GET` | `/sinistros` | `docusmart-listar` | Lista sinistros do usuário | Cognito JWT |

> Os dois últimos endpoints fazem parte do roadmap de produção (Sprint 2-3).

---

## 🐛 Troubleshooting

| Problema | Solução |
|----------|---------|
| `ModuleNotFoundError: No module named 'strands'` | Layer do Strands não está adicionado na Lambda |
| `AccessDeniedException` no Textract | Falta `AmazonTextractFullAccess` na role |
| `AccessDeniedException` no Bedrock | Falta `AmazonBedrockFullAccess` ou modelo não habilitado |
| `Task timed out after 3.00 seconds` | Timeout da Lambda precisa ser ≥ 60 segundos |
| `ResourceNotFoundException` no DynamoDB | Nome da tabela errado ou variável `DYNAMO_TABLE_NAME` não configurada |
| Textract retorna texto vazio | Documento pode ser imagem escaneada de baixa qualidade |
| CORS error no frontend | Verificar configuração de CORS no API Gateway |
| `401 Unauthorized` | Token Cognito expirado ou JWT Authorizer mal configurado |

---

## 🧪 Testes

```bash
# Instalar dependências
pip install -r requirements.txt

# Rodar testes unitários
pytest tests/

# Verificar sintaxe
python -m py_compile src/lambda_analisar/lambda_function.py
python -m py_compile src/lambda_consultar/lambda_function.py
```

---

## 🤝 Como Contribuir

Veja o arquivo [CONTRIBUTING.md](CONTRIBUTING.md) para detalhes sobre como reportar bugs, sugerir melhorias e enviar Pull Requests.

---

## 📜 Licença

Este projeto está sob a licença MIT. Veja o arquivo [LICENSE](LICENSE) para detalhes.

---

<p align="center">
  <strong>DocuSmart</strong> — Desenvolvido pela Equipe 8 · Hackathon EDN 2026<br/>
  <sub>Powered by Amazon Strands Agents SDK + AWS Serverless</sub>
</p>
