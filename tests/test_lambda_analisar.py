from __future__ import annotations

import base64
import json
from decimal import Decimal
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError

from src.lambda_analisar import lambda_function as analisar


@pytest.fixture(autouse=True)
def reset_clients(monkeypatch: pytest.MonkeyPatch) -> None:
    """Garante isolamento de clientes cacheados e variáveis de ambiente entre testes."""
    analisar._textract_client = None
    analisar._dynamodb_resource = None
    monkeypatch.setenv("DYNAMO_TABLE_NAME", "docusmart-test-resultados")
    monkeypatch.setenv("DOCUMENTS_BUCKET", "docusmart-test-bucket")


def test_missing_body_returns_400() -> None:
    response = analisar.lambda_handler({}, None)

    assert response["statusCode"] == 400
    assert response["headers"]["Content-Type"].startswith("application/json")
    assert "error" in json.loads(response["body"])


def test_invalid_json_body_returns_400() -> None:
    response = analisar.lambda_handler({"body": "{json-invalido"}, None)

    assert response["statusCode"] == 400
    assert "JSON" in json.loads(response["body"])["error"]


def test_unauthorized_bucket_returns_403() -> None:
    event = {"body": json.dumps({"bucket": "outro-bucket", "key": "sinistro.pdf"})}

    response = analisar.lambda_handler(event, None)

    assert response["statusCode"] == 403
    assert "não autorizado" in json.loads(response["body"])["error"]


def test_invalid_extension_and_path_traversal_return_400() -> None:
    bad_ext = analisar.lambda_handler(
        {"body": json.dumps({"bucket": "docusmart-test-bucket", "key": "arquivo.exe"})},
        None,
    )
    assert bad_ext["statusCode"] == 400

    traversal = analisar.lambda_handler(
        {"body": json.dumps({"bucket": "docusmart-test-bucket", "key": "../segredo.pdf"})},
        None,
    )
    assert traversal["statusCode"] == 400


def test_base64_encoded_event_is_supported() -> None:
    raw = json.dumps({"key": "uploads/bo.png"}).encode("utf-8")
    event = {
        "body": base64.b64encode(raw).decode("utf-8"),
        "isBase64Encoded": True,
    }
    agent_output = json.dumps(
        {
            "id": "uuid-123",
            "tipo_documento": "Boletim de Ocorrência",
            "resumo": "Colisão leve sem vítimas. Veículo encaminhado para reparo.",
            "campos_extraidos": {"data": "10/06/2026"},
            "processado_em": "2026-06-10T12:00:00Z",
        }
    )

    with (
        patch.object(analisar, "BedrockModel"),
        patch.object(analisar, "Agent") as mock_agent_cls,
    ):
        mock_agent_cls.return_value.return_value = f"```json\n{agent_output}\n```"
        response = analisar.lambda_handler(event, None)

    assert response["statusCode"] == 200
    body = json.loads(response["body"])
    assert body["id"] == "uuid-123"
    assert body["tipo_documento"] == "Boletim de Ocorrência"


def test_extrair_texto_imagem_usa_api_sincrona() -> None:
    mock_textract = MagicMock()
    mock_textract.detect_document_text.return_value = {
        "Blocks": [
            {"BlockType": "PAGE", "Text": "ignorar"},
            {"BlockType": "LINE", "Text": "Boletim de Ocorrência"},
            {"BlockType": "LINE", "Text": "Valor: R$ 4.500,00"},
        ]
    }
    analisar._textract_client = mock_textract

    texto = analisar.extrair_texto_do_documento("docusmart-test-bucket", "bo_teste.png")

    assert texto == "Boletim de Ocorrência Valor: R$ 4.500,00"
    mock_textract.detect_document_text.assert_called_once()
    mock_textract.start_document_text_detection.assert_not_called()


def test_extrair_texto_pdf_usa_api_assincrona_com_paginacao() -> None:
    mock_textract = MagicMock()
    mock_textract.start_document_text_detection.return_value = {"JobId": "job-1"}
    mock_textract.get_document_text_detection.side_effect = [
        {"JobStatus": "IN_PROGRESS"},
        {
            "JobStatus": "SUCCEEDED",
            "Blocks": [{"BlockType": "LINE", "Text": "Página 1"}],
            "NextToken": "tok-2",
        },
        {
            "JobStatus": "SUCCEEDED",
            "Blocks": [{"BlockType": "LINE", "Text": "Página 2"}],
        },
    ]
    analisar._textract_client = mock_textract

    with patch.object(analisar.time, "sleep"):
        texto = analisar.extrair_texto_do_documento("docusmart-test-bucket", "laudo.pdf")

    assert texto == "Página 1 Página 2"
    mock_textract.detect_document_text.assert_not_called()
    assert mock_textract.get_document_text_detection.call_count == 3


def test_extrair_texto_pdf_falha_no_job_levanta_runtime_error() -> None:
    mock_textract = MagicMock()
    mock_textract.start_document_text_detection.return_value = {"JobId": "job-fail"}
    mock_textract.get_document_text_detection.return_value = {
        "JobStatus": "FAILED",
        "StatusMessage": "Arquivo corrompido",
    }
    analisar._textract_client = mock_textract

    with pytest.raises(RuntimeError, match="Arquivo corrompido"):
        analisar.extrair_texto_do_documento("docusmart-test-bucket", "corrompido.pdf")


def test_salvar_resultado_dynamodb_converte_float_e_gera_metadados() -> None:
    mock_table = MagicMock()
    mock_resource = MagicMock()
    mock_resource.Table.return_value = mock_table
    analisar._dynamodb_resource = mock_resource

    raw_json = analisar.salvar_resultado_dynamodb(
        {
            "tipo_documento": "Nota Fiscal",
            "resumo": "Reparo automotivo realizado na oficina credenciada.",
            "campos_extraidos": {"valor_num": 4850.75},
        }
    )

    saved_response = json.loads(raw_json)
    assert saved_response["id"]
    assert saved_response["processado_em"].endswith("Z")

    put_item_arg = mock_table.put_item.call_args.kwargs["Item"]
    assert put_item_arg["campos_extraidos"]["valor_num"] == Decimal("4850.75")


def test_s3_missing_object_returns_404() -> None:
    event = {"body": json.dumps({"bucket": "docusmart-test-bucket", "key": "inexistente.pdf"})}
    s3_error = ClientError(
        {"Error": {"Code": "InvalidS3ObjectException", "Message": "Unable to get object"}},
        "StartDocumentTextDetection",
    )

    with (
        patch.object(analisar, "BedrockModel"),
        patch.object(analisar, "Agent") as mock_agent_cls,
    ):
        mock_agent_cls.return_value.side_effect = s3_error
        response = analisar.lambda_handler(event, None)

    assert response["statusCode"] == 404
    assert "não encontrado" in json.loads(response["body"])["error"]


def test_agent_invalid_json_returns_502() -> None:
    event = {"body": json.dumps({"bucket": "docusmart-test-bucket", "key": "bo.pdf"})}

    with (
        patch.object(analisar, "BedrockModel"),
        patch.object(analisar, "Agent") as mock_agent_cls,
    ):
        mock_agent_cls.return_value.return_value = "Resposta sem JSON estruturado"
        response = analisar.lambda_handler(event, None)

    assert response["statusCode"] == 502
