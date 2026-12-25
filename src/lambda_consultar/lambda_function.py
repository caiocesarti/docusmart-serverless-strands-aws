"""Lambda handler para GET /sinistro/{id}.

Consulta o parecer estruturado de um sinistro previamente salvo no DynamoDB.
"""

from __future__ import annotations

import json
import logging
import os
from typing import Any

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)
logger.setLevel(os.getenv("LOG_LEVEL", "INFO").upper())

MAX_ID_LENGTH = 128
JSON_HEADERS = {"Content-Type": "application/json; charset=utf-8"}

_dynamodb_resource: Any = None


def _get_dynamodb_table() -> Any:
    global _dynamodb_resource
    if _dynamodb_resource is None:
        _dynamodb_resource = boto3.resource("dynamodb")
    return _dynamodb_resource.Table(os.environ["DYNAMO_TABLE_NAME"])


def _json_response(status_code: int, payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "statusCode": status_code,
        "headers": JSON_HEADERS,
        "body": json.dumps(payload, ensure_ascii=False, default=str),
    }


def _extract_sinistro_id(event: Any) -> str | None:
    if not isinstance(event, dict):
        return None

    path_params = event.get("pathParameters")
    raw_id = path_params.get("id") if isinstance(path_params, dict) else None
    if not raw_id:
        raw_id = event.get("id")

    if not isinstance(raw_id, str):
        return None

    cleaned = raw_id.strip()
    if not cleaned or len(cleaned) > MAX_ID_LENGTH or any(ord(ch) < 32 for ch in cleaned):
        return None

    return cleaned


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    request_id = getattr(context, "aws_request_id", None)
    sinistro_id = _extract_sinistro_id(event)

    if not sinistro_id:
        return _json_response(
            400,
            {"error": 'O parâmetro "id" é obrigatório e deve ser válido.'},
        )

    try:
        table = _get_dynamodb_table()
        response = table.get_item(Key={"id": sinistro_id})
    except ClientError as exc:
        error_code = exc.response.get("Error", {}).get("Code", "Unknown")
        logger.exception(
            "Falha ao consultar DynamoDB",
            extra={"request_id": request_id, "sinistro_id": sinistro_id, "error_code": error_code},
        )
        return _json_response(500, {"error": "Erro ao consultar o registro no banco de dados."})
    except Exception:
        logger.exception(
            "Erro inesperado ao consultar sinistro",
            extra={"request_id": request_id, "sinistro_id": sinistro_id},
        )
        return _json_response(500, {"error": "Erro interno ao consultar o sinistro."})

    item = response.get("Item")
    if not item:
        logger.info(
            "Sinistro não encontrado",
            extra={"request_id": request_id, "sinistro_id": sinistro_id},
        )
        return _json_response(404, {"error": "Sinistro não encontrado."})

    return _json_response(200, item)
