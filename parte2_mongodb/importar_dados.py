import psycopg
from psycopg.rows import dict_row
from pymongo import MongoClient
from getpass import getpass
from datetime import date, datetime
from decimal import Decimal

host = input("Endpoint do PostgreSQL da AWS: ").strip()
senha_postgres = getpass("Senha do PostgreSQL: ")
senha_mongo = getpass("Senha do MongoDB: ")

tabelas = {
    "usuario": 28,
    "professor": 15,
    "departamento": 6,
    "curso": 5,
    "estudante": 13,
    "vinculo": 13,
    "projeto": 5,
    "plano": 6,
    "disciplina": 19,
    "semestre": 2,
    "sala": 0,
    "horario": 0,
    "turma": 27,
    "leciona": 22,
    "alocacao": 0,
    "cursa": 77
}


def converter(valor):
    if isinstance(valor, Decimal):
        return int(valor)

    if isinstance(valor, date):
        return datetime(valor.year, valor.month, valor.day)

    return valor


try:
    with psycopg.connect(
        host=host,
        port=5432,
        dbname="universidade",
        user="postgres",
        password=senha_postgres,
        sslmode="require",
        row_factory=dict_row
    ) as postgres:

        with MongoClient(
            host="127.0.0.1",
            port=27017,
            username="crud",
            password=senha_mongo,
            authSource="universidade",
            serverSelectionTimeoutMS=5000
        ) as mongo:

            banco = mongo["universidade"]
            dados = {}

            with postgres.cursor() as cursor:

                for tabela in tabelas:
                    cursor.execute(
                        f"SELECT * FROM universidade.{tabela}"
                    )

                    registros = cursor.fetchall()

                    if len(registros) != tabelas[tabela]:
                        raise ValueError(
                            f"Quantidade diferente na tabela {tabela}: "
                            f"{len(registros)} registros encontrados."
                        )

                    if banco[tabela].count_documents({}) != 0:
                        raise ValueError(
                            f"A colecao {tabela} ja possui dados."
                        )

                    dados[tabela] = [
                        {
                            campo: converter(valor)
                            for campo, valor in registro.items()
                        }
                        for registro in registros
                    ]

            for tabela, documentos in dados.items():
                if documentos:
                    banco[tabela].insert_many(documentos)

                print(f"{tabela}: {len(documentos)} registros importados")

            print("\nImportacao concluida com sucesso!")

except Exception as erro:
    print("Erro:", erro)