# Como Contribuir

Obrigado pelo interesse em contribuir com o **DocuSmart**!

## Fluxo sugerido

1. Faça um **Fork** do repositório e crie uma branch a partir da `main`:
   ```bash
   git checkout -b feat/descricao-curta
   ```
2. Crie um ambiente virtual Python 3.12 e instale as dependências de desenvolvimento:
   ```bash
   python -m venv .venv
   pip install -r requirements.txt
   ```
3. Implemente sua alteração mantendo as funções Lambda enxutas, tipadas e cobertas por testes unitários offline (com mocks em `tests/`).
4. Execute os mesmos checks do CI antes de abrir o Pull Request:
   ```bash
   ruff check .
   ruff format --check .
   pytest -v
   cfn-lint template.yaml
   ```
5. Use [Conventional Commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, `refactor:`, `test:`, `docs:`, `ci:`) e abra o Pull Request descrevendo o contexto e o que foi validado.

## Diretrizes técnicas

- **Python 3.12** com type hints e formatação padronizada pelo `ruff`.
- **Segurança por padrão:** evite policies `*FullAccess` no `template.yaml` e valide toda entrada externa.
- **Empacotamento limpo:** `boto3` (runtime Lambda) e `strands-agents` (Lambda Layer) não devem ser duplicados em `src/lambda_*/requirements.txt`.
