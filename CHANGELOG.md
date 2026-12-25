# Changelog

Todas as mudanças relevantes deste projeto são documentadas neste arquivo, seguindo o padrão [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) e [Semantic Versioning](https://semver.org/).

## [1.0.0] - 2026-12-25

Primeira versão pública estável do laboratório **DocuSmart**, endurecida com boas práticas de engenharia serverless na AWS.

### Adicionado
- **IAM Least Privilege** em `template.yaml` para ambas as Lambdas (substituindo policies `*FullAccess`).
- **Política de bucket S3 enforce-TLS** (`aws:SecureTransport: false`), versionamento com expiração de versões antigas e PITR habilitado no DynamoDB.
- **CloudWatch LogGroups** com retenção explícita (14 dias por padrão) e logging estruturado em JSON nas Lambdas.
- **Validação defensiva de entrada** em `POST /analisar-sinistro` (extensões permitidas, proteção contra path traversal, restrição ao bucket autorizado e suporte a eventos Base64).
- **Suíte de testes unitários offline** cobrindo `lambda_analisar` e `lambda_consultar` (mocks de Textract síncrono/assíncrono paginado, DynamoDB com conversão `Decimal`, Bedrock/Agent e tratamento de erros).
- **Pipeline de CI atualizado** com `ruff` (lint, formatação e regras de segurança Bandit), `pytest` e validação do template SAM via `cfn-lint`.
- **Documentação revisada** com diagramas Mermaid, trade-offs arquiteturais explícitos e guia reproduzível via AWS SAM.

### Corrigido
- Stage da HTTP API alterado para `$default` em `template.yaml` para alinhar com o output `ApiEndpoint`.
- Timeout da Lambda de análise ajustado para `29s` (compatível com o limite de 30s do API Gateway HTTP API).
- Pacote PyPI corrigido de `strands` para `strands-agents` em `requirements.txt` e CI.
- Conversão automática de `float` para `Decimal` antes de gravar no DynamoDB e geração determinística de `id` e `processado_em` (UTC ISO-8601) no código Python.
- Limite explícito de polling e propagação correta de falhas em jobs assíncronos do Amazon Textract.
- Prevenção de HTML injection/XSS no frontend Streamlit com `html.escape()` e reutilização do componente de visualização na aba de consultas.
