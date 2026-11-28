import os
import json
import time
import logging
import unicodedata
import boto3

from decimal import Decimal
from geopy.geocoders import Nominatim
from botocore.exceptions import ClientError

# Configuração de logs
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# DynamoDB
dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(os.environ["TABLE_NAME"])

# Geocodificador
geolocator = Nominatim(
    user_agent="projeto_atendimento_pos_venda/1.0",
    timeout=15
)


def normalizar(texto):
    """Remove acentos e padroniza texto para comparação."""
    if not texto:
        return ""

    texto = unicodedata.normalize("NFKD", str(texto))
    texto = "".join(
        caractere for caractere in texto
        if not unicodedata.combining(caractere)
    )

    return texto.strip().casefold()


def validar_localizacao(location, cidade_esperada):
    """Verifica se o resultado pertence ao Brasil e à cidade cadastrada."""

    if not location or not location.raw:
        return False, "Localização não encontrada"

    detalhes = location.raw.get("address", {})

    pais = detalhes.get("country_code", "")
    estado = detalhes.get("state", "")

    cidade_encontrada = (
        detalhes.get("city")
        or detalhes.get("municipality")
        or detalhes.get("town")
        or detalhes.get("village")
        or ""
    )

    if pais.lower() != "br":
        return False, "Resultado não pertence ao Brasil"

    if normalizar(estado) != normalizar("Rio de Janeiro"):
        return False, f"Estado incompatível: {estado}"

    if normalizar(cidade_encontrada) != normalizar(cidade_esperada):
        return False, f"Cidade incompatível: {cidade_encontrada}"

    return True, "Localização validada"


def buscar_assistencias():
    """Lê todos os registros da tabela, respeitando a paginação do Scan."""

    registros = []
    resposta = table.scan()

    registros.extend(resposta.get("Items", []))

    while "LastEvaluatedKey" in resposta:
        resposta = table.scan(
            ExclusiveStartKey=resposta["LastEvaluatedKey"]
        )
        registros.extend(resposta.get("Items", []))

    return registros


def lambda_handler(event, context):

    resultados = []

    try:
        assistencias = buscar_assistencias()

        logger.info(
            "Total de assistências encontradas: %s",
            len(assistencias)
        )

        for indice, assistencia in enumerate(assistencias):

            assistencia_id = assistencia.get("assistencia_id")
            endereco = assistencia.get("endereco")
            cidade = assistencia.get("cidade")

            if not assistencia_id or not endereco or not cidade:
                resultados.append({
                    "assistencia_id": assistencia_id,
                    "status": "IGNORADO",
                    "motivo": "ID, endereço ou cidade ausente"
                })
                continue
            # Verifica se as coordenadas já existem
            if (
                assistencia.get("latitude") is not None
                and assistencia.get("longitude") is not None
            ):
                resultados.append({
                    "assistencia_id": assistencia_id,
                    "status": "JA_POSSUI_COORDENADAS"
                })

                logger.info(
                    "Assistência %s já possui coordenadas. Pulando consulta.",
                    assistencia_id
                )
                continue

            # Evita consultas muito próximas ao Nominatim.
            if indice > 0:
                time.sleep(1.1)

            consulta = (
                f"{endereco}, {cidade}, "
                "Rio de Janeiro, Brasil"
            )

            logger.info(
                "Consultando %s: %s",
                assistencia_id,
                consulta
            )

            try:
                location = geolocator.geocode(
                    consulta,
                    country_codes="br",
                    exactly_one=True,
                    addressdetails=True
                )

                valido, motivo = validar_localizacao(
                    location,
                    cidade
                )

                if not valido:
                    resultados.append({
                        "assistencia_id": assistencia_id,
                        "status": "NAO_ATUALIZADO",
                        "motivo": motivo
                    })
                    continue

                latitude = Decimal(str(location.latitude))
                longitude = Decimal(str(location.longitude))

                # Atualiza somente depois da validação.
                table.update_item(
                    Key={
                        "assistencia_id": assistencia_id
                    },
                    UpdateExpression=(
                        "SET latitude = :lat, longitude = :lon"
                    ),
                    ExpressionAttributeValues={
                        ":lat": latitude,
                        ":lon": longitude
                    }
                )

                resultados.append({
                    "assistencia_id": assistencia_id,
                    "status": "ATUALIZADO",
                    "latitude": str(latitude),
                    "longitude": str(longitude),
                    "endereco_encontrado": location.address
                })

                logger.info(
                    "Coordenadas atualizadas para %s",
                    assistencia_id
                )

            except Exception as erro:
                logger.exception(
                    "Erro ao processar %s",
                    assistencia_id
                )

                resultados.append({
                    "assistencia_id": assistencia_id,
                    "status": "ERRO",
                    "motivo": str(erro)
                })

        return {
            "statusCode": 200,
            "body": json.dumps(
                {
                    "total": len(assistencias),
                    "resultados": resultados
                },
                ensure_ascii=False
            )
        }

    except ClientError as erro:
        logger.exception("Erro ao acessar o DynamoDB")

        return {
            "statusCode": 500,
            "body": json.dumps({
                "erro": "Erro ao acessar o DynamoDB",
                "detalhes": str(erro)
            })
        }

    except Exception as erro:
        logger.exception("Erro inesperado")

        return {
            "statusCode": 500,
            "body": json.dumps({
                "erro": "Erro inesperado",
                "detalhes": str(erro)
            })
        }