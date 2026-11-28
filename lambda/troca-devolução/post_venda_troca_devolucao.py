
import os
import json
import logging
import boto3

from datetime import datetime, timezone
from uuid import uuid4

logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Conexão com DynamoDB
dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(os.environ["TABLE_NAME"])


def obter_parametros(event):
    """Lê os parâmetros enviados pelo Amazon Connect."""

    if isinstance(event.get("Details"), dict):
        return event["Details"].get("Parameters", {})

    return event


def lambda_handler(event, context):

    try:
        # 1. Receber os dados
        parametros = obter_parametros(event)

        tipo_solicitacao = str(
            parametros.get("tipo_solicitacao", "")
        ).strip().upper()

        produto = str(
            parametros.get("produto", "")
        ).strip()

        motivo = str(
            parametros.get("motivo", "")
        ).strip()

        nota_fiscal = str(
            parametros.get("nota_fiscal", "")
        ).strip()

        if tipo_solicitacao not in ["TROCA", "DEVOLUCAO"]:
            return {
                "mensagem": "Tipo de solicitação inválido.",
                "status": "DADOS_INVALIDOS"
            }

        if not all([nota_fiscal, produto, motivo]):
            return {
                "mensagem": "Não foi possível registrar a solicitação. Verifique os dados informados.",
                "status": "DADOS_INCOMPLETOS"
            }

        # 2. Gerar protocolo único
        agora = datetime.now(timezone.utc)

        protocolo = (
            f"PV-{agora.strftime('%Y%m%d')}-"
            f"{uuid4().hex[:6].upper()}"
        )

        # 3. Criar registro
        item = {
            "protocolo": protocolo,
            "tipo_solicitacao": tipo_solicitacao,
            "nota_fiscal": nota_fiscal,
            "produto": produto,
            "motivo": motivo,
            "data_abertura": agora.isoformat(),
            "status": "ABERTA"
        }

        # 4. Salvar no DynamoDB
        table.put_item(
            Item=item,
            ConditionExpression="attribute_not_exists(protocolo)"
        )

        logger.info(
            "Solicitação registrada com protocolo: %s",
            protocolo
        )

        # 5. Retornar resultado ao Connect
        return {
            "mensagem": (
                "Sua solicitação foi registrada com sucesso! "
                f"Seu protocolo é {protocolo}."
            ),
            "protocolo": protocolo,
            "status": "ABERTA",
            "tipo_solicitacao": tipo_solicitacao
        }

    except Exception:
        logger.exception("Erro ao registrar solicitação.")

        return {
            "mensagem": "Não foi possível registrar sua solicitação neste momento. Tente novamente ou solicite atendimento humano.",
            "status": "ERRO"
        }


# from datetime import datetime, timezone

# # Exemplo de regra: 7 dias para devolução, 30 dias para troca
# PRAZO_DEVOLUCAO = 7
# PRAZO_TROCA = 30

# # Supondo que você passe 'data_compra' no formato YYYY-MM-DD vindo do Lex/Connect
# data_compra_str = parametros.get("data_compra") # Ex: "2026-03-01"

# if data_compra_str:
#     data_compra = datetime.strptime(data_compra_str, "%Y-%m-%d").replace(tzinfo=timezone.utc)
#     dias_passados = (agora - data_compra).days
    
#     limite = PRAZO_DEVOLUCAO if tipo_solicitacao == "DEVOLUCAO" else PRAZO_TROCA
    
#     if dias_passados > limite:
#         return {
#             "mensagem": f"Infelizmente o prazo para {tipo_solicitacao.lower()} expirou. O limite é de {limite} dias.",
#             "status": "FORA_DO_PRAZO",
#             "dias_passados": dias_passados
#         }