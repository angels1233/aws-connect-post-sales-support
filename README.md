# Atendimento Inteligente de Pós-Venda com Amazon Connect

![AWS](https://img.shields.io/badge/AWS-Cloud-FF9900?style=for-the-badge&logo=amazonwebservices&logoColor=white)
![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Amazon Connect](https://img.shields.io/badge/Amazon_Connect-232F3E?style=for-the-badge)
![Amazon Lex](https://img.shields.io/badge/Amazon_Lex-232F3E?style=for-the-badge)
![DynamoDB](https://img.shields.io/badge/DynamoDB-4053D6?style=for-the-badge&logo=amazondynamodb&logoColor=white)
![AWS Lambda](https://img.shields.io/badge/AWS_Lambda-FF9900?style=for-the-badge&logo=awslambda&logoColor=white)

## Sobre o projeto

Este projeto consiste no desenvolvimento de uma solução inteligente de atendimento pós-venda em nuvem, utilizando serviços da Amazon Web Services (AWS).

A proposta é automatizar demandas recorrentes de atendimento ao cliente no setor de varejo e e-commerce, permitindo que o consumidor resolva suas solicitações de maneira rápida e intuitiva, com a possibilidade de encaminhamento para um atendente humano quando necessário.

A solução integra inteligência artificial conversacional, processamento serverless, armazenamento de dados NoSQL e APIs externas, centralizando a experiência de atendimento por meio do Amazon Connect.

## Objetivos

- Automatizar processos recorrentes de atendimento pós-venda.
- Reduzir a necessidade de intervenção humana em solicitações simples.
- Proporcionar uma experiência de atendimento mais ágil e intuitiva.
- Integrar diferentes serviços AWS em uma arquitetura serverless.
- Preservar o contexto do atendimento durante a transferência para um agente humano.
- Demonstrar a aplicação prática de tecnologias em nuvem na resolução de problemas de negócio.

## Funcionalidades

### 1. Consulta de garantia e relato de defeitos

O cliente pode informar os dados do produto para consultar a situação da garantia.

O assistente virtual realiza a coleta das seguintes informações:

- Modelo do produto.
- Número de série.
- Nota fiscal.

Esses dados são encaminhados para uma função Lambda, responsável por consultar o DynamoDB, validar as informações e verificar a vigência da garantia.

### 2. Localização de assistências técnicas

O cliente pode informar seu CEP ou cidade para localizar as assistências técnicas mais próximas.

A solução utiliza:

- ViaCEP para consulta de endereços.
- Nominatim para geocodificação.
- Geopy para cálculo de distâncias geodésicas.
- Amazon DynamoDB para armazenamento das assistências cadastradas.

Após identificar a localização do cliente, o sistema calcula a distância entre as assistências disponíveis e retorna as três mais próximas, apresentando nome, endereço, telefone e horário de funcionamento.

O fluxo também possui tratamento para endereços inválidos, permitindo uma nova tentativa de consulta sem a necessidade de reiniciar todo o atendimento.

### 3. Solicitação de troca ou devolução

O assistente virtual coleta as informações necessárias para registrar uma solicitação de troca ou devolução de produto.

As informações são processadas por uma função Lambda e armazenadas no DynamoDB, gerando um protocolo único para acompanhamento da solicitação.

### 4. Transferência para atendimento humano

Quando necessário, o cliente pode ser encaminhado para uma fila de atendimento humano no Amazon Connect.

A solução foi projetada para preservar as informações coletadas durante a interação com o assistente virtual, facilitando a continuidade do atendimento pelo agente.

## Arquitetura da solução

A arquitetura utiliza serviços gerenciados da AWS, evitando a necessidade de provisionamento e manutenção de servidores dedicados.

O Amazon Connect é responsável pela orquestração do atendimento, enquanto o Amazon Lex interpreta as intenções do cliente e coleta as informações necessárias. As funções Lambda executam as regras de negócio e realizam a comunicação com o DynamoDB e APIs externas.

<!-- Inserir aqui o diagrama de arquitetura do projeto -->

### Fluxo de funcionamento

1. O cliente inicia uma interação com o Amazon Connect.
2. O fluxo de atendimento direciona a interação para o Amazon Lex.
3. O assistente virtual identifica a intenção do cliente.
4. As informações necessárias são coletadas por meio dos slots configurados.
5. O Amazon Connect invoca a função Lambda correspondente à solicitação.
6. A função Lambda executa as regras de negócio e consulta os serviços necessários.
7. O resultado é retornado ao cliente.
8. Quando necessário, o atendimento é encaminhado para um agente humano.

## Tecnologias utilizadas

| Tecnologia | Aplicação no projeto |
|---|---|
| Amazon Connect | Orquestração dos fluxos de atendimento e gerenciamento de filas |
| Amazon Lex V2 | Reconhecimento de intenções e inteligência artificial conversacional |
| AWS Lambda | Processamento serverless e execução das regras de negócio |
| Amazon DynamoDB | Armazenamento e consulta de dados NoSQL |
| AWS IAM | Gerenciamento de permissões e acesso aos recursos |
| Python | Desenvolvimento das funções Lambda |
| ViaCEP | Consulta de informações de endereços |
| Nominatim | Geocodificação de endereços |
| Geopy | Cálculo de distâncias geográficas |
| Boto3 | Integração entre Python e serviços AWS |
| JSON | Configuração de fluxos e comunicação entre componentes |
| Git e GitHub | Versionamento e documentação do projeto |

## Estrutura do repositório

```text
aws-connect-post-sales-support/
│
├── amazon-connect/
│   ├── post-sales-flow.json
│   └── customer-queue-flow.json
│
├── amazon-lex/
│   └── post-sales-bot.zip
│
├── lambda/
│   ├── assistance/
│   │   ├── lambda_function.py
│   │   └── requirements.txt
│   ├── warranty/
│   │   └── lambda_function.py
│   └── exchange-return/
│       └── lambda_function.py
│
├── dynamodb/
│   ├── table-schemas.json
│   ├── assistencias-sample.json
│   ├── garantias-sample.json
│   └── solicitacoes-sample.json
│
├── tests/
│   ├── assistance-event.json
│   ├── warranty-event.json
│   └── exchange-return-event.json
│
├── docs/
│   ├── architecture.png
│   ├── technical-documentation.pdf
│   └── screenshots/
│
├── .gitignore
└── README.md
```

## Funções Lambda

| Função | Responsabilidade |
|---|---|
| `post_venda_assistencia` | Identificação da localização do cliente, geocodificação e busca das assistências técnicas mais próximas |
| `post_venda_garantia` | Validação dos dados do produto e verificação da vigência da garantia |
| `post_venda_troca_devolucao` | Registro de solicitações de troca e devolução e geração de protocolos |

As funções foram desenvolvidas de forma independente, separando as responsabilidades de cada jornada de atendimento e facilitando a manutenção da solução.

## Modelagem de dados

O Amazon DynamoDB foi utilizado como camada de persistência da aplicação.

### AssistenciasTecnicas

Responsável pelo armazenamento das informações das assistências técnicas cadastradas.

**Partition Key:** `assistencia_id`

Principais atributos:

- Nome.
- Endereço.
- Cidade.
- CEP.
- Telefone.
- Horário de funcionamento.
- Latitude e longitude.

### Garantias

Responsável pelo armazenamento das informações dos produtos e suas respectivas garantias.

**Partition Key:** `numero_serie`

Principais atributos:

- Modelo do produto.
- Nota fiscal.
- Data da compra.
- Período de garantia.
- Status da garantia.

### SolicitacoesPosVenda

Responsável pelo registro das solicitações realizadas pelos clientes.

**Partition Key:** `protocolo`

Principais atributos:

- Tipo de solicitação.
- Número do pedido.
- Produto.
- Nota fiscal.
- Motivo da solicitação.
- Data de abertura.
- Status.

## Configuração do ambiente

### Pré-requisitos

- Conta AWS ativa.
- Instância do Amazon Connect.
- Acesso ao Amazon Lex V2.
- Permissões para criação de funções Lambda e tabelas DynamoDB.
- Python 3.
- AWS CLI, caso a configuração seja realizada por linha de comando.

### Etapas de implantação

1. Criar as tabelas no Amazon DynamoDB.
2. Inserir os registros fictícios para testes.
3. Criar as funções Lambda e instalar suas respectivas dependências.
4. Configurar as permissões IAM necessárias.
5. Importar o bot no Amazon Lex V2.
6. Criar uma versão e configurar o alias do bot.
7. Associar o bot e as funções Lambda à instância do Amazon Connect.
8. Importar os fluxos de atendimento.
9. Atualizar as referências dos recursos de acordo com a conta AWS utilizada.
10. Configurar as filas, os agentes e os horários de atendimento.
11. Publicar os fluxos e realizar os testes de integração.

O ambiente original foi desenvolvido na região `us-east-1`.

## Testes e validações

Durante o desenvolvimento, foram realizados testes individuais dos componentes e testes de integração entre os serviços.

Os principais cenários de validação incluem:

- Consulta de garantia vigente.
- Validação das informações do produto.
- Busca de assistências técnicas por CEP.
- Busca de assistências técnicas por cidade.
- Tratamento de endereços inválidos.
- Ordenação das assistências por distância.
- Registro de solicitações de pós-venda.
- Geração de protocolos.
- Integração entre Amazon Connect, Amazon Lex e AWS Lambda.

## Arquitetura da solução

![Arquitetura AWS](docs/Aquitetura.png)

## Fluxo de atendimento

![Contact Flow](docs/Fluxograma-inicial.png)

## Demonstração

![Assistência técnica](docs/screenshots/interação-assistencia1.png)
![Assistência técnica](docs/screenshots/interação-assistencia2.png)
![Assistência técnica](docs/screenshots/interação-assistencia3.png)

## Desafios técnicos e soluções

Durante o desenvolvimento, alguns desafios exigiram ajustes na arquitetura e na comunicação entre os serviços.

### Geocodificação de endereços

A busca direta por determinados CEPs apresentou inconsistências no serviço de geocodificação.

Para contornar esse problema, foi implementada uma integração com o ViaCEP, permitindo obter informações complementares do endereço antes de realizar a geocodificação.

### Comunicação entre Amazon Connect e AWS Lambda

Foi necessário adequar a estrutura dos dados enviados e retornados pelas funções Lambda para permitir que os resultados fossem interpretados corretamente pelo fluxo de atendimento.

### Gerenciamento de intenções e slots

A configuração das intenções no Amazon Lex exigiu ajustes nas etapas de conversação, na coleta de informações e nas condições de continuidade do diálogo.

### Tratamento de entradas inválidas

Foram adicionadas validações ao fluxo de atendimento para lidar com informações incorretas e permitir novas tentativas, evitando que o cliente precise reiniciar toda a jornada.

## Segurança

O projeto considera boas práticas de segurança e gerenciamento de recursos em nuvem, incluindo:

- Controle de acesso por meio do AWS IAM.
- Utilização de dados fictícios para testes.
- Separação das responsabilidades entre os componentes.
- Remoção de credenciais e informações sensíveis dos arquivos públicos.

## Melhorias futuras

- Provisionamento da infraestrutura utilizando Terraform.
- Implementação de pipelines de CI/CD com GitHub Actions.
- Ampliação da cobertura de testes automatizados.
- Monitoramento de métricas operacionais com Amazon CloudWatch.
- Desenvolvimento de dashboards com indicadores de atendimento.
- Aprimoramento dos mecanismos de tratamento de erros e fallback.
- Expansão das funcionalidades do assistente virtual.

## Aprendizados

O desenvolvimento deste projeto permitiu aplicar conhecimentos de computação em nuvem, programação, integração de APIs, bancos de dados NoSQL e inteligência artificial conversacional em um cenário próximo ao encontrado no mercado.

Além da implementação técnica, o projeto proporcionou experiência na resolução de problemas de integração, na definição de regras de negócio e na construção de uma solução orientada à experiência do cliente.

## Documentação oficial

- [Amazon Connect](https://docs.aws.amazon.com/connect/)
- [Amazon Lex V2](https://docs.aws.amazon.com/lexv2/)
- [AWS Lambda](https://docs.aws.amazon.com/lambda/)
- [Amazon DynamoDB](https://docs.aws.amazon.com/dynamodb/)
- [ViaCEP](https://viacep.com.br/)
- [Geopy](https://geopy.readthedocs.io/)

## Colaboradores

Projeto desenvolvido em equipe como parte de uma atividade prática de desenvolvimento de soluções em nuvem AWS.

<table>
  <tr>
    <td align="center" width="180">
      <img src="https://github.com/angels1233.png" width="100" alt="Mateus Moura"/>
      <br>
      <b>Mateus Moura</b>
      <br><br>
      <a href="https://www.linkedin.com/in/mateuseamoura/"><img src="https://img.shields.io/badge/LinkedIn-0077B5?style=flat-square&logo=linkedin&logoColor=white" alt="LinkedIn"/></a>
      <a href="https://github.com/angels1233"><img src="https://img.shields.io/badge/GitHub-24292F?style=flat-square&logo=github&logoColor=white" alt="GitHub"/></a>
    </td>
     <td align="center" width="180">
      <img src="https://github.com/monicas27.png" width="100" alt="Monica Silva"/>
      <br>
      <b>Monica Silva</b>
      <br><br>
      <a href="www.linkedin.com/in/monicasilvadesouza"><img src="https://img.shields.io/badge/LinkedIn-0077B5?style=flat-square&logo=linkedin&logoColor=white" alt="LinkedIn"/></a>
      <a href="https://github.com/monicas27"><img src="https://img.shields.io/badge/GitHub-24292F?style=flat-square&logo=github&logoColor=white" alt="GitHub"/></a>
    </td>
    </td>
     <td align="center" width="180">
      <img src="https://github.com/Marcelino85.png" width="100" alt="Monica Silva"/>
      <br>
      <b>Marcelino Albuquerque</b>
      <br><br>
      <a href="https://www.linkedin.com/in/marcelino-albuquerque-developer"><img src="https://img.shields.io/badge/LinkedIn-0077B5?style=flat-square&logo=linkedin&logoColor=white" alt="LinkedIn"/></a>
      <a href="https://github.com/Marcelino85"><img src="https://img.shields.io/badge/GitHub-24292F?style=flat-square&logo=github&logoColor=white" alt="GitHub"/></a>
    </td>
  </tr>
</table>