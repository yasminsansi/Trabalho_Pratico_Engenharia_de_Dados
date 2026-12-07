# Trabalho Prático de Engenharia de Dados

**Universidade:** Universidade Federal de Sergipe (UFS)  
**Disciplina:** Engenharia de Dados  
**Professor:** André Britto de Carvalho  
**Discente:** Yasmin Silva Santos  
**Turma:** 2026.2

## Parte 1 - PostgreSQL

CRUD desenvolvido em Python para as tabelas usuario, professor, turma e leciona do esquema universidade.

## Parte 2 - MongoDB

Mapeamento das 16 tabelas do esquema universidade para o modelo orientado a documentos.

O CRUD foi desenvolvido para as coleções usuario, estudante, curso e vinculo.

## Arquivos

- `parte1.py`: CRUD relacional.
- `parte2.py`: CRUD MongoDB.
- `modelagem_mongodb.py`: criação das coleções, validadores e índices.
- `importar_dados.py`: importação dos dados do PostgreSQL para o MongoDB.

## Instalação das dependências

```bash
python -m pip install -r requirements.txt
```

## Execução

### Parte 1

```bash
python parte1_postgresql/parte1.py
```

### Parte 2

```bash
python parte2_mongodb/parte2.py
```

Os bancos de dados estão hospedados na AWS. As informações de conexão são fornecidas durante a execução dos programas.

Para o MongoDB, é necessário estabelecer o túnel SSH antes da execução.

Os scripts de modelagem e importação foram utilizados na configuração inicial do MongoDB e não precisam ser executados novamente no ambiente já configurado.

## Parte 3

Integração dos dados do PostgreSQL, MongoDB e dos arquivos CSV da UFS utilizando o Apache Hop. Os arquivos dessa etapa são entregues separadamente.
