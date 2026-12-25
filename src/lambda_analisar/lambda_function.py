"""Lambda handler para POST /analisar-sinistro.

Orquestra OCR (Amazon Textract), classificação/extração via Amazon Bedrock
(Strands Agents SDK) e persistência estruturada no Amazon DynamoDB.
"""

from __future__ import annotations

import base64
import json
import logging
import os
import re
import time
import uuid
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

import boto3
from botocore.exceptions import ClientError
from strands import Agent
from strands.models import BedrockModel
from strands.tools import tool

logger = logging.getLogger(__name__)
logger.setLevel(os.getenv("LOG_LEVEL", "INFO").upper())

ALLOWED_EXTENSIONS = frozenset({".pdf", ".png", ".jpg", ".jpeg"})
DEFAULT_MODEL_ID = "us.amazon.nova-lite-v1:0"
TEXTRACT_POLL_INTERVAL_SECONDS = 0.5
TEXTRACT_MAX_POLL_ATTEMPTS = 40
MAX_KEY_LENGTH = 1024
JSON_HEADERS = {"Content-Type": "application/json; charset=utf-8"}

SYSTEM_PROMPT = (
    "Você é um especialista em análise de sinistros de seguro. "
    "Use as ferramentas disponíveis para: "
    "1) extrair o texto do documento usando extrair_texto_do_documento, "
    "2) classificar o tipo do documento como exatamente um destes: "
    "Boletim de Ocorrência, Laudo Médico, Nota Fiscal, Documento de Identidade ou Outro, "
    "3) extrair campos relevantes (data, valor, local, envolvidos), "
    "4) gerar um resumo objetivo de 2 frases em português, "
    "5) salvar o resultado no DynamoDB usando salvar_resultado_dynamodb. "
    "IMPORTANTE: ao chamar salvar_resultado_dynamodb, envie um dicionário com as chaves: "
    '{"tipo_documento": "...", "resumo": "resumo de 2 frases", '
    '"campos_extraidos": {"data": "...", "valor": "...", "local": "...", '
    '"envolvidos": ["nome1", "nome2"]}}. '
    "Os campos id e processado_em serão preenchidos automaticamente pela ferramenta. "
    "Após salvar, responda APENAS com o JSON retornado pela ferramenta, sem texto extra ou markdown."
)

_textract_client: Any = None
_dynamodb_resource: Any = None


def _get_textract_client() -> Any:
    global _textract_client
    if _textract_client is None:
        _textract_client = boto3.client("textract")
    return _textract_client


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


def _to_dynamodb_compatible(data: Any) -> Any:
    """Converte floats Python para Decimal antes de gravar no DynamoDB."""
    return json.loads(
        json.dumps(data, ensure_ascii=False, default=str),
        parse_float=Decimal,
    )


def _extract_lines(blocks: list[dict[str, Any]]) -> str:
    return " ".join(block["Text"] for block in blocks if block.get("BlockType") == "LINE")


def _extract_text_async(textract: Any, bucket: str, key: str) -> str:
    start_resp = textract.start_document_text_detection(
        DocumentLocation={"S3Object": {"Bucket": bucket, "Name": key}}
    )
    job_id = start_resp["JobId"]

    for _ in range(TEXTRACT_MAX_POLL_ATTEMPTS):
        get_resp = textract.get_document_text_detection(JobId=job_id)
        status = get_resp.get("JobStatus")

        if status == "SUCCEEDED":
            blocks = list(get_resp.get("Blocks", []))
            next_token = get_resp.get("NextToken")
            while next_token:
                page = textract.get_document_text_detection(JobId=job_id, NextToken=next_token)
                blocks.extend(page.get("Blocks", []))
                next_token = page.get("NextToken")
            return _extract_lines(blocks)

        if status == "FAILED":
            detail = get_resp.get("StatusMessage", "erro desconhecido")
            raise RuntimeError(f"Job assíncrono do Textract ({job_id}) falhou: {detail}")

        time.sleep(TEXTRACT_POLL_INTERVAL_SECONDS)

    raise TimeoutError(f"Job assíncrono do Textract ({job_id}) excedeu o tempo limite.")


def _parse_event_body(event: Any) -> tuple[dict[str, Any] | None, str | None]:
    if not isinstance(event, dict):
        return None, "Evento inválido."

    if "body" not in event:
        return event, None

    raw_body = event["body"]
    if raw_body is None or raw_body == "":
        return {}, None

    if isinstance(raw_body, dict):
        return raw_body, None

    if isinstance(raw_body, str):
        if event.get("isBase64Encoded"):
            try:
                raw_body = base64.b64decode(raw_body).decode("utf-8")
            except (ValueError, UnicodeDecodeError):
                return None, "Corpo da requisição em Base64 inválido."
        try:
            parsed = json.loads(raw_body)
        except json.JSONDecodeError:
            return None, "Corpo da requisição não contém JSON válido."
        if not isinstance(parsed, dict):
            return None, "O corpo JSON deve ser um objeto."
        return parsed, None

    return None, "Formato de body não suportado."


def _validate_request(
    body: dict[str, Any],
) -> tuple[str | None, str | None, int | None, str | None]:
    allowed_bucket = os.getenv("DOCUMENTS_BUCKET", "").strip()
    bucket = str(body.get("bucket") or allowed_bucket).strip()
    key = str(body.get("key") or "").strip()

    if not bucket or not key:
        return (
            None,
            None,
            400,
            'Os campos "bucket" e "key" são obrigatórios.',
        )

    if allowed_bucket and bucket != allowed_bucket:
        return None, None, 403, "Bucket não autorizado para esta função."

    if len(key) > MAX_KEY_LENGTH or key.startswith("/") or ".." in Path(key).parts:
        return None, None, 400, 'O campo "key" possui formato inválido.'

    extension = Path(key).suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        allowed = ", ".join(sorted(ALLOWED_EXTENSIONS))
        return (
            None,
            None,
            400,
            f"Extensão de arquivo não suportada ({extension or 'sem extensão'}). Permitidas: {allowed}.",
        )

    return bucket, key, None, None


def _parse_agent_json(raw_text: str) -> dict[str, Any] | None:
    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", cleaned, re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1)

    for candidate in (cleaned,):
        try:
            parsed = json.loads(candidate)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            pass

    brace_match = re.search(r"(\{.*\})", cleaned, re.DOTALL)
    if brace_match:
        try:
            parsed = json.loads(brace_match.group(1))
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            return None

    return None


@tool
def extrair_texto_do_documento(bucket: str, key: str) -> str:
    """Extrai o texto de um documento no S3 usando Amazon Textract."""
    textract = _get_textract_client()

    if key.lower().endswith(".pdf"):
        return _extract_text_async(textract, bucket, key)

    try:
        resp = textract.detect_document_text(Document={"S3Object": {"Bucket": bucket, "Name": key}})
        return _extract_lines(resp.get("Blocks", []))
    except ClientError as exc:
        error_code = exc.response.get("Error", {}).get("Code", "")
        if error_code == "UnsupportedDocumentException":
            return _extract_text_async(textract, bucket, key)
        raise


@tool
def salvar_resultado_dynamodb(resultado: dict[str, Any]) -> str:
    """Salva o resultado estruturado no DynamoDB com ID e timestamp UTC determinísticos."""
    item = dict(resultado)
    item["id"] = str(uuid.uuid4())
    item["processado_em"] = datetime.now(UTC).isoformat().replace("+00:00", "Z")

    table = _get_dynamodb_table()
    table.put_item(Item=_to_dynamodb_compatible(item))
    return json.dumps(item, ensure_ascii=False, default=str)


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    request_id = getattr(context, "aws_request_id", None)
    body, parse_error = _parse_event_body(event)
    if parse_error or body is None:
        return _json_response(400, {"error": parse_error or "Payload inválido."})

    bucket, key, status_code, validation_error = _validate_request(body)
    if validation_error or not bucket or not key:
        return _json_response(
            status_code or 400, {"error": validation_error or "Payload inválido."}
        )

    model_id = os.getenv("BEDROCK_MODEL_ID", DEFAULT_MODEL_ID)
    logger.info(
        "Iniciando análise de sinistro",
        extra={"request_id": request_id, "bucket": bucket, "key": key, "model_id": model_id},
    )

    try:
        agente = Agent(
            model=BedrockModel(model_id=model_id),
            tools=[extrair_texto_do_documento, salvar_resultado_dynamodb],
            system_prompt=SYSTEM_PROMPT,
        )
        resposta = agente(
            f'Analise o documento localizado no bucket "{bucket}" com a chave "{key}".'
        )
    except ClientError as exc:
        error_code = exc.response.get("Error", {}).get("Code", "Unknown")
        logger.exception(
            "Falha em chamada de serviço AWS",
            extra={"request_id": request_id, "error_code": error_code},
        )
        if error_code in {"InvalidS3ObjectException", "NoSuchKey"}:
            return _json_response(404, {"error": "Documento não encontrado no bucket S3."})
        return _json_response(502, {"error": "Falha ao processar documento nos serviços AWS."})
    except TimeoutError:
        logger.exception("Timeout no processamento do documento", extra={"request_id": request_id})
        return _json_response(504, {"error": "Tempo limite excedido ao processar o documento."})
    except Exception:
        logger.exception("Erro inesperado ao analisar sinistro", extra={"request_id": request_id})
        return _json_response(500, {"error": "Erro interno ao processar a análise do sinistro."})

    parsed = _parse_agent_json(str(resposta))
    if parsed is None:
        logger.error(
            "Agente retornou resposta fora do formato JSON", extra={"request_id": request_id}
        )
        return _json_response(502, {"error": "Resposta do agente não está em formato JSON válido."})

    logger.info(
        "Análise concluída com sucesso",
        extra={"request_id": request_id, "sinistro_id": parsed.get("id")},
    )
    return _json_response(200, parsed)
