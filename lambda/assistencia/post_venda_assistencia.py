
import os
import json
import re
import logging
import boto3
from urllib.request import urlopen
from urllib.error import URLError, HTTPError
from geopy.geocoders import Nominatim
from geopy.distance import geodesic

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


def responder(status_code, dados):
    """Padroniza a resposta da Lambda."""
    return {
        "statusCode": status_code,
        "body": json.dumps(dados, ensure_ascii=False)
    }


def validar_entrada(event):
    """Identifica automaticamente se a entrada é CEP ou cidade."""

    # Parâmetros enviados pelo Amazon Connect
    if isinstance(event.get("Details"), dict):
        event = event["Details"].get("Parameters", {})

    # Compatibilidade com API Gateway
    elif isinstance(event.get("body"), str):
        event = json.loads(event["body"])

    elif isinstance(event.get("body"), dict):
        event = event["body"]

    # Recebe o conteúdo como texto
    valor = str(event.get("valor", "")).strip()

    uf = str(event.get("uf", "")).strip()

    if not valor:
        raise ValueError("Informe um CEP ou uma cidade.")

    # Remove caracteres não numéricos
    digitos = re.sub(r"\D", "", valor)

    # Verifica se a entrada contém somente números
    # e separadores comuns de CEP
    entrada_numerica = re.fullmatch(
        r"[\d\s.-]+",
        valor
    ) is not None

    if entrada_numerica:

        if len(digitos) != 8:
            raise ValueError(
                "CEP inválido. Informe os 8 dígitos do CEP."
            )

        tipo_busca = "cep"
        valor = digitos

    else:
        tipo_busca = "cidade"

    logger.info(
        "Tipo de busca identificado: %s | Valor: %s",
        tipo_busca,
        valor
    )

    return tipo_busca, valor, uf

def consultar_viacep(cep):
    """Consulta o endereço brasileiro através do ViaCEP."""

    url = f"https://viacep.com.br/ws/{cep}/json/"

    try:
        with urlopen(url, timeout=5) as resposta:
            dados = json.loads(resposta.read().decode("utf-8"))

        if dados.get("erro"):
            raise ValueError("CEP não encontrado no ViaCEP.")

        logger.info(
            "CEP localizado: %s | Cidade: %s | UF: %s",
            cep,
            dados.get("localidade"),
            dados.get("uf")
        )

        return dados

    except (HTTPError, URLError, TimeoutError) as erro:
        logger.exception("Erro ao consultar ViaCEP.")
        raise RuntimeError(
            "Não foi possível consultar o serviço ViaCEP."
        ) from erro

def localizar_cliente(tipo_busca, valor, uf):
    """Obtém latitude e longitude do cliente."""

    if tipo_busca == "cep":

        # 1. Consultar o CEP no ViaCEP
        endereco = consultar_viacep(valor)

        # 2. Montar endereço para o Nominatim
        partes = [
            endereco.get("logradouro"),
            endereco.get("bairro"),
            endereco.get("localidade"),
            endereco.get("uf"),
            "Brasil"
        ]

        consulta = ", ".join(
            parte for parte in partes if parte
        )

    else:
        # Busca direta por cidade
        consulta = (
            f"{valor}, {uf}, Brasil"
            if uf
            else f"{valor}, Brasil"
        )

    logger.info("Consultando geolocalização: %s", consulta)

    # 3. Obter coordenadas através do Nominatim
    location = geolocator.geocode(
        consulta,
        country_codes="br",
        exactly_one=True,
        addressdetails=True
    )

    if not location:
        raise ValueError(
            "Não foi possível localizar o endereço informado."
        )

    detalhes = location.raw.get("address", {})

    if detalhes.get("country_code", "").lower() != "br":
        raise ValueError(
            "A localização encontrada não pertence ao Brasil."
        )

    return {
        "latitude": location.latitude,
        "longitude": location.longitude,
        "endereco_encontrado": location.address
    }


def buscar_assistencias():
    """Consulta todos os registros da tabela DynamoDB."""

    registros = []
    resposta = table.scan()

    registros.extend(resposta.get("Items", []))

    while "LastEvaluatedKey" in resposta:
        resposta = table.scan(
            ExclusiveStartKey=resposta["LastEvaluatedKey"]
        )
        registros.extend(resposta.get("Items", []))

    return registros


def calcular_distancia(cliente, assistencia):
    """Calcula a distância geográfica em quilômetros."""

    coordenadas_cliente = (
        cliente["latitude"],
        cliente["longitude"]
    )

    coordenadas_assistencia = (
        float(assistencia["latitude"]),
        float(assistencia["longitude"])
    )

    distancia = geodesic(
        coordenadas_cliente,
        coordenadas_assistencia
    ).kilometers

    return round(distancia, 2)


def lambda_handler(event, context):

    try:
        # 1. Validar entrada
        tipo_busca, valor, uf = validar_entrada(event)

        logger.info(
            "Tipo de busca: %s | Valor: %s",
            tipo_busca,
            valor
        )

        # 2. Localizar o cliente
        cliente = localizar_cliente(tipo_busca, valor, uf)

        # 3. Consultar assistências no DynamoDB
        assistencias = buscar_assistencias()

        # 4. Calcular distâncias
        resultados = []

        for assistencia in assistencias:

            latitude = assistencia.get("latitude")
            longitude = assistencia.get("longitude")

            if latitude is None or longitude is None:
                continue

            distancia = calcular_distancia(
                cliente,
                assistencia
            )

            resultados.append({
                "assistencia_id": assistencia["assistencia_id"],
                "nome": assistencia["nome"],
                "endereco": assistencia["endereco"],
                "cep": assistencia["cep"],
                "telefone": assistencia["telefone"],
                "horario": assistencia["horario"],
                "distancia_km": distancia
            })

        # 5. Ordenar da menor para a maior distância
        resultados.sort(key=lambda item: item["distancia_km"])

        # 6. Selecionar as três assistências mais próximas
        mais_proximas = resultados[:3]

        if not mais_proximas:
            return {
                "mensagem": (
                    "Não encontramos assistências técnicas disponíveis "
                    "para sua consulta neste momento. "
                    "Por favor, solicite atendimento humano."
                ),
                "total_encontrado": "0",
                "status": "SEM_RESULTADOS"
            }

        # 7. Montar uma mensagem para o chat
        linhas = [
            "Encontrei as seguintes assistências técnicas próximas:"
        ]

        for indice, item in enumerate(mais_proximas, start=1):
            linhas.append(
                f"{indice}. {item['nome']}\n"
                f"Endereço: {item['endereco']}\n"
                f"Telefone: {item['telefone']}\n"
                f"Horário: {item['horario']}"
            )

        mensagem = "\n\n".join(linhas)

        # 8. Retornar um JSON compatível com o Connect
        return {
            "mensagem": mensagem,
            "total_encontrado": str(len(resultados))
        }

    except ValueError as erro:
        logger.warning("Entrada inválida: %s", erro)

        return {
            "mensagem": str(erro),
            "total_encontrado": "0",
            "status": "ERRO_VALIDACAO"
        }

    except Exception as erro:
        logger.exception("Erro durante a busca de assistências.")

        return {
            "mensagem": (
                "Não foi possível realizar a busca de assistências "
                "técnicas neste momento. "
                "Por favor, tente novamente ou solicite "
                "atendimento humano."
            ),
            "total_encontrado": "0",
            "status": "ERRO_INTERNO"
        }