from pymongo import MongoClient
from getpass import getpass

# Tipos de dados utilizados nas colecoes

def texto(tamanho=None):
    regra = {"bsonType": ["string", "null"]}
    if tamanho is not None:
        regra["maxLength"] = tamanho
    return regra


def inteiro():
    return {"bsonType": ["int", "null"]}


def numero():
    return {"bsonType": ["int", "long", "double", "null"]}


def data():
    return {"bsonType": ["date", "null"]}


def cpf():
    return {
        "bsonType": ["int", "long", "null"],
        "minimum": -9999999999999,
        "maximum": 9999999999999
    }


def enum(valores):
    return {
        "bsonType": ["string", "null"],
        "enum": valores + [None]
    }


def lista_textos():
    return {
        "bsonType": ["array", "null"],
        "items": {"bsonType": ["string", "null"]}
    }


# Criacao das colecoes com validacao e chave primaria

def criar_colecao(banco, nome, campos, chaves, obrigatorios=()):

    exigidos = list(chaves) + list(obrigatorios)

    for campo in exigidos:
        campos[campo]["bsonType"] = [
            tipo for tipo in campos[campo]["bsonType"]
            if tipo != "null"
        ]

    campos["_id"] = {"bsonType": "objectId"}

    validacao = {
        "$jsonSchema": {
            "bsonType": "object",
            "required": exigidos,
            "properties": campos,
            "additionalProperties": False
        }
    }

    if nome not in banco.list_collection_names():
        banco.create_collection(nome, validator=validacao)
    elif banco[nome].options().get("validator") != validacao:
        raise ValueError("Validacao diferente na colecao " + nome)

    banco[nome].create_index(
        [(campo, 1) for campo in chaves],
        unique=True
    )

    print("Colecao", nome, "configurada com sucesso!")


def criar_modelagem(banco):

    # 1 - Usuario

    criar_colecao(banco, "usuario", {
        "cpf": cpf(),
        "nome": texto(100),
        "data_nascimento": data(),
        "email": lista_textos(),
        "telefone": lista_textos(),
        "login": texto(45),
        "senha": texto(32)
    }, ["cpf"], ["nome"])

    banco.usuario.create_index(
        "login",
        unique=True,
        partialFilterExpression={
            "login": {"$type": "string"}
        }
    )

    # 2 - Professor

    criar_colecao(banco, "professor", {
        "mat_professor": texto(7),
        "cpf": cpf(),
        "departamento": texto(5),
        "formacao": enum([
            "Graduação", "Especialização",
            "Mestrado", "Doutorado"
        ]),
        "data_admissao": data(),
        "tipo_jornada_trabalho": enum([
            "20h", "40h", "DE"
        ]),
        "salario": numero()
    }, ["mat_professor"])

    banco.professor.create_index(
        "cpf",
        unique=True,
        partialFilterExpression={
            "cpf": {"$type": "number"}
        }
    )

    # 3 - Departamento

    criar_colecao(banco, "departamento", {
        "cod_depto": texto(5),
        "nome": texto(50),
        "chefe": texto(7),
        "orcamento": {
            **numero(),
            "minimum": 0,
            "exclusiveMinimum": True
        },
        "comissal": numero()
    }, ["cod_depto"], ["nome"])

    # 4 - Curso

    criar_colecao(banco, "curso", {
        "idcurso": inteiro(),
        "nome": texto(100),
        "grau": enum([
            "Bacharelado", "Licenciatura Plena"
        ]),
        "turno": enum([
            "Matutino", "Vespertino",
            "Noturno", "Turno Indefinido"
        ]),
        "campus": texto(100),
        "nivel": enum([
            "Graduação", "Mestrado",
            "Doutorado", "Lato"
        ])
    }, ["idcurso"], ["nome", "turno"])

    banco.curso.create_index(
        [
            ("nome", 1),
            ("turno", 1),
            ("campus", 1),
            ("nivel", 1)
        ],
        unique=True,
        partialFilterExpression={
            "campus": {"$type": "string"},
            "nivel": {"$type": "string"}
        }
    )

    # 5 - Estudante

    criar_colecao(banco, "estudante", {
        "mat_estudante": texto(7),
        "cpf": cpf(),
        "mc": {
            **inteiro(),
            "minimum": -99,
            "maximum": 99
        },
        "ano_ingresso": inteiro()
    }, ["mat_estudante"])

    banco.estudante.create_index(
        "cpf",
        unique=True,
        partialFilterExpression={
            "cpf": {"$type": "number"}
        }
    )

    # 6 - Vinculo

    criar_colecao(banco, "vinculo", {
        "idvinculo": inteiro(),
        "mat_estudante": texto(7),
        "curso": inteiro(),
        "data_entrada": data(),
        "status": enum([
            "Ativo", "Cancelada",
            "Formando", "Graduado"
        ]),
        "data_saida": data()
    }, ["idvinculo"])

    # 7 - Projeto

    criar_colecao(banco, "projeto", {
        "id_projeto": inteiro(),
        "descricao": texto()
    }, ["id_projeto"])

    # 8 - Plano

    criar_colecao(banco, "plano", {
        "id_projeto": inteiro(),
        "mat_professor": texto(7),
        "mat_estudante": texto(7),
        "ano": inteiro()
    }, ["mat_estudante", "ano"])

    # 9 - Disciplina

    criar_colecao(banco, "disciplina", {
        "cod_disc": texto(8),
        "nome": texto(40),
        "pre_req": texto(8),
        "creditos": {
            **inteiro(),
            "minimum": 1,
            "maximum": 11
        },
        "depto_responsavel": texto(5)
    }, ["cod_disc"], ["nome"])

    # 10 - Semestre

    criar_colecao(banco, "semestre", {
        "ano": inteiro(),
        "semestre": inteiro(),
        "data_inicio": data(),
        "data_fom": data()
    }, ["ano", "semestre"])

    # 11 - Sala

    criar_colecao(banco, "sala", {
        "id_sala": inteiro(),
        "descricao": texto()
    }, ["id_sala"])

    # 12 - Horario

    criar_colecao(banco, "horario", {
        "id_horario": inteiro(),
        "dia": texto(15),
        "slot": inteiro()
    }, ["id_horario"], ["dia", "slot"])

    # 13 - Turma

    criar_colecao(banco, "turma", {
        "id_turma": inteiro(),
        "cod_disc": texto(8),
        "numero": inteiro(),
        "ano": inteiro(),
        "semestre": inteiro()
    }, ["id_turma"], ["cod_disc"])

    banco.turma.create_index(
        [
            ("cod_disc", 1),
            ("numero", 1),
            ("semestre", 1),
            ("ano", 1)
        ],
        unique=True,
        partialFilterExpression={
            "numero": {"$type": "int"},
            "semestre": {"$type": "int"},
            "ano": {"$type": "int"}
        }
    )

    # 14 - Leciona

    criar_colecao(banco, "leciona", {
        "id_turma": inteiro(),
        "mat_professor": texto(7)
    }, ["id_turma", "mat_professor"])

    # 15 - Alocacao

    criar_colecao(banco, "alocacao", {
        "id_turma": inteiro(),
        "id_horario": inteiro(),
        "id_sala": inteiro()
    }, ["id_turma", "id_horario"])

    banco.alocacao.create_index(
        [("id_horario", 1), ("id_sala", 1)],
        unique=True,
        partialFilterExpression={
            "id_sala": {"$type": "int"}
        }
    )

    # 16 - Cursa

    criar_colecao(banco, "cursa", {
        "mat_estudante": texto(7),
        "id_turma": inteiro(),
        "nota": numero()
    }, ["mat_estudante", "id_turma"])


# Conexao com o MongoDB da AWS pelo tunel SSH

senha = getpass("Digite a senha do MongoDB: ")

try:
    with MongoClient(
        host="127.0.0.1",
        port=27017,
        username="crud",
        password=senha,
        authSource="universidade",
        serverSelectionTimeoutMS=5000
    ) as conexao:

        banco = conexao["universidade"]

        criar_modelagem(banco)

        print("\nModelagem concluida com sucesso!")
        print("Total de colecoes:", len(banco.list_collection_names()))

except Exception as erro:
    print("Erro:", erro)