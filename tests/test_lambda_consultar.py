from __future__ import annotations

import json
from unittest.mock import MagicMock

import pytest
from botocore.exceptions import ClientError

from src.lambda_consultar import lambda_function as consultar


@pytest.fixture(autouse=True)
def reset_clients(monkeypatch: pytest.MonkeyPatch) -> None:
    consultar._dynamodb_resource = None
    monkeypatch.setenv("DYNAMO_TABLE_NAME", "docusmart-test-resultados")


def test_missing_id_returns_400() -> None:
    response = consultar.lambda_handler({}, None)

    assert response["statusCode"] == 400
    assert response["headers"]["Content-Type"].startswith("application/json")
    assert "error" in json.loads(response["body"])


def test_existing_item_returns_200() -> None:
    mock_table = MagicMock()
    mock_table.get_item.return_value = {
        "Item": {
            "id": "sinistro-123",
            "tipo_documento": "Laudo Médico",
            "resumo": "Atendimento emergencial sem fraturas.",
        }
    }
    mock_resource = MagicMock()
    mock_resource.Table.return_value = mock_table
    consultar._dynamodb_resource = mock_resource

    response = consultar.lambda_handler({"pathParameters": {"id": "sinistro-123"}}, None)

    assert response["statusCode"] == 200
    body = json.loads(response["body"])
    assert body["id"] == "sinistro-123"
    assert body["tipo_documento"] == "Laudo Médico"
    mock_table.get_item.assert_called_once_with(Key={"id": "sinistro-123"})


def test_unknown_item_returns_404() -> None:
    mock_table = MagicMock()
    mock_table.get_item.return_value = {}
    mock_resource = MagicMock()
    mock_resource.Table.return_value = mock_table
    consultar._dynamodb_resource = mock_resource

    response = consultar.lambda_handler({"pathParameters": {"id": "nao-existe"}}, None)

    assert response["statusCode"] == 404
    assert "não encontrado" in json.loads(response["body"])["error"]


def test_dynamodb_client_error_returns_500() -> None:
    mock_table = MagicMock()
    mock_table.get_item.side_effect = ClientError(
        {"Error": {"Code": "InternalServerError", "Message": "DynamoDB indisponível"}},
        "GetItem",
    )
    mock_resource = MagicMock()
    mock_resource.Table.return_value = mock_table
    consultar._dynamodb_resource = mock_resource

    response = consultar.lambda_handler({"id": "sinistro-123"}, None)

    assert response["statusCode"] == 500
    assert "error" in json.loads(response["body"])
