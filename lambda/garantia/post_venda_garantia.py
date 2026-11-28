
import os
import json
import logging
import boto3

from datetime import date
from calendar import monthrange

logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Conexão com o DynamoDB
dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(os.environ["TABLE_NAME"])


def obter_parametros(event):
    """Lê os parâmetros enviados pelo Amazon Connect."""

    if isinstance(event.get("Details"), dict):
        return event["Details"].get("Parameters", {})

    return event


def adicionar_meses(data, meses):
    """Adiciona meses a uma data, respeitando o último dia do mês."""

    mes_total = data.month - 1 + meses

    ano = data.year + mes_total // 12
    mes = mes_total % 12 + 1

    dia = min(data.day, monthrange(ano, mes)[1])

    return date(ano, mes, dia)


def lambda_handler(event, context):

    try:
        # 1. Receber os dados do cliente
        parametros = obter_parametros(event)

        modelo = str(
            parametros.get("modelo", "")
        ).strip().upper()

        numero_serie = str(
            parametros.get("numero_serie", "")
        ).strip().upper()

        nota_fiscal = str(
            parametros.get("nota_fiscal", "")
        ).strip().upper()

        if not modelo or not numero_serie or not nota_fiscal:
            return {
                "mensagem": "Não foi possível validar a garantia. Verifique se todos os dados foram informados.",
                "status_garantia": "DADOS_INCOMPLETOS"
            }

        logger.info(
            "Consultando garantia do produto: %s",
            numero_serie
        )

        # 2. Consultar o produto no DynamoDB
        resposta = table.get_item(
            Key={
                "numero_serie": numero_serie
            }
        )

        produto = resposta.get("Item")

        if not produto:
            return {
                "mensagem": "Não encontramos um produto cadastrado com esse número de série. Confira os dados ou solicite atendimento humano.",
                "status_garantia": "NAO_ENCONTRADO"
            }

        # 3. Conferir os dados informados
        modelo_cadastrado = str(
            produto.get("modelo", "")
        ).strip().upper()

        nota_cadastrada = str(
            produto.get("nota_fiscal", "")
        ).strip().upper()

        if modelo != modelo_cadastrado or nota_fiscal != nota_cadastrada:
            return {
                "mensagem": "Os dados informados não correspondem ao cadastro do produto. Confira o modelo, número de série e nota fiscal.",
                "status_garantia": "DADOS_DIVERGENTES"
            }

        # 4. Verificar o status da garantia
        status = str(
            produto.get("status", "")
        ).strip().upper()

        if status != "ATIVA":
            return {
                "mensagem": "O cadastro do produto não possui uma garantia ativa. Entre em contato com nosso atendimento.",
                "status_garantia": status or "INDEFINIDO"
            }

        # 5. Calcular a validade
        data_compra = date.fromisoformat(
            produto["data_compra"]
        )

        garantia_meses = int(
            produto["garantia_meses"]
        )

        if garantia_meses <= 0:
            raise ValueError("Prazo de garantia inválido.")

        data_fim = adicionar_meses(
            data_compra,
            garantia_meses
        )

        hoje = date.today()

        if hoje <= data_fim:
            mensagem = (
                "Os dados do produto foram validados com sucesso! "
                f"A garantia está vigente até {data_fim.strftime('%d/%m/%Y')}. "
                "Seu atendimento poderá prosseguir pelo fluxo de garantia."
            )

            status_garantia = "VIGENTE"

        else:
            mensagem = (
                "Os dados do produto foram validados, "
                f"mas a garantia expirou em {data_fim.strftime('%d/%m/%Y')}. "
                "Entre em contato com nosso atendimento para receber orientações."
            )

            status_garantia = "EXPIRADA"

        # 6. Retornar resultado ao Amazon Connect
        return {
            "mensagem": mensagem,
            "status_garantia": status_garantia,
            "modelo": modelo,
            "numero_serie": numero_serie
        }

    except Exception as erro:
        logger.exception("Erro ao consultar garantia.")

        return {
            "mensagem": "Não foi possível consultar a garantia neste momento. Tente novamente ou solicite atendimento humano.",
            "status_garantia": "ERRO"
        }

