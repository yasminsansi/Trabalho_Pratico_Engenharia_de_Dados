from datetime import date, datetime
from getpass import getpass
from math import isfinite
from os import getenv

import psycopg
from psycopg.rows import dict_row


# Funcoes de leitura e validacao dos campos

# Lê o que foi digitado e retira os espacos do início e do fim.
def ler(mensagem):
    return input(mensagem).strip()


# Lê um texto e repete a pergunta se faltar um campo obrigatorio ou se o tamanho for excedido.
def texto(mensagem, tamanho=None, obrigatorio=False):
    while True:
        valor = ler(mensagem)
        if obrigatorio and not valor:
            print("Erro: campo obrigatorio.\n")
        elif tamanho is not None and len(valor) > tamanho:
            print(f"Erro: limite de {tamanho} caracteres.\n")
        else:
            return valor or None


# Usa a leitura de texto sem permitir que o campo fique vazio.
def texto_obrigatorio(mensagem, tamanho=None):
    return texto(mensagem, tamanho, obrigatorio=True)


# Lê um numero inteiro e verifica se esta dentro dos limites permitidos.
def inteiro(mensagem, minimo=-2147483648, maximo=2147483647, obrigatorio=False):
    while True:
        valor = ler(mensagem)
        if not valor:
            if not obrigatorio:
                return None
            print("Erro: campo obrigatorio.\n")
            continue
        try:
            numero = int(valor)
        except ValueError:
            print("Erro: informe um numero inteiro.\n")
            continue
        if minimo <= numero <= maximo:
            return numero
        print(f"Erro: informe um valor entre {minimo} e {maximo}.\n")


# Lê um inteiro sem aceitar que o campo fique vazio.
def inteiro_obrigatorio(mensagem, minimo=-2147483648, maximo=2147483647):
    return inteiro(mensagem, minimo, maximo, obrigatorio=True)


# Lê um numero real, aceitando ponto ou virgula como separador decimal.
def real(mensagem, obrigatorio=False):
    while True:
        valor = ler(mensagem)
        if not valor:
            if not obrigatorio:
                return None
            print("Erro: campo obrigatorio.\n")
            continue
        try:
            numero = float(valor.replace(",", "."))
            if isfinite(numero):
                return numero
        except ValueError:
            pass
        print("Erro: informe um numero finito valido.\n")


# Lê o CPF como numero inteiro positivo, respeitando o limite de 13 digitos do modelo.
def ler_cpf(mensagem, obrigatorio=False):
    return inteiro(mensagem, 1, 9999999999999, obrigatorio)


# Mostra as opcoes permitidas e repete a pergunta se o valor for invalido.
def escolha(campo, valores, obrigatorio=False):
    mensagem = campo + " (" + "/".join(valores) + "): "
    while True:
        valor = texto(mensagem, obrigatorio=obrigatorio)
        if valor is None or valor in valores:
            return valor
        print("Erro: " + campo + " invalido. Valores permitidos: "
              + ", ".join(valores) + ".\n")


# Valida a data digitada e retorna o texto para ser convertido pelo PostgreSQL.
def data(mensagem):
    while True:
        valor = ler(mensagem)
        if not valor:
            return None
        try:
            datetime.strptime(valor, "%Y-%m-%d")
            return valor
        except ValueError:
            print("Erro: data invalida. Use o formato AAAA-MM-DD.\n")


# Separa os e-mails ou telefones por virgula e descarta os itens vazios.
def lista(mensagem):
    valor = ler(mensagem)
    itens = [item.strip() for item in valor.split(",") if item.strip()]
    return itens or None


# Lê a senha sem exibi-la. Na atualizacao, permite manter ou remover a senha anterior.
def ler_senha(atual=None, atualizando=False):
    mensagem = "Senha: "
    if atualizando:
        mensagem = "Senha (Enter para manter, :limpar para remover): "
    while True:
        valor = getpass(mensagem)
        if atualizando and valor == "":
            return atual
        if atualizando and valor == ":limpar":
            return None
        if len(valor) <= 32:
            return valor or None
        print("Erro: limite de 32 caracteres.\n")


# Solicita uma confirmacao antes de excluir e aceita apenas s ou n.
def confirmar_exclusao():
    print("\nAtencao: a exclusao pode afetar registros relacionados.")
    while True:
        resposta = ler("Confirma a exclusao? (s/n): ").lower()
        if resposta in ("s", "n"):
            return resposta == "s"
        print("Erro: digite s ou n.\n")


# Consultas usadas para verificar as chaves antes de gravar.
CPF_USUARIO = "SELECT 1 FROM universidade.usuario WHERE cpf = %s"
LOGIN_USUARIO = "SELECT 1 FROM universidade.usuario WHERE login = %s"
CPF_PROFESSOR = "SELECT 1 FROM universidade.professor WHERE cpf = %s"
MATRICULA_PROFESSOR = "SELECT 1 FROM universidade.professor WHERE mat_professor = %s"
COD_DEPARTAMENTO = "SELECT 1 FROM universidade.departamento WHERE cod_depto = %s"
COD_DISCIPLINA = "SELECT 1 FROM universidade.disciplina WHERE cod_disc = %s"
ID_TURMA = "SELECT 1 FROM universidade.turma WHERE id_turma = %s"
PAR_SEMESTRE = "SELECT 1 FROM universidade.semestre WHERE ano = %s AND semestre = %s"
PAR_LECIONA = "SELECT 1 FROM universidade.leciona WHERE id_turma = %s AND mat_professor = %s"


# Executa uma consulta para verificar se o registro existe no PostgreSQL.
def existe(cursor, consulta, parametros):
    cursor.execute(consulta, parametros)
    return cursor.fetchone() is not None


# Verifica se a chave esta disponivel, permitindo manter o valor atual na atualizacao.
def chave_disponivel(cursor, consulta, leitor, atual=None):
    while True:
        valor = leitor()
        if valor is None or valor == atual or not existe(cursor, consulta, (valor,)):
            return valor
        print("Erro: ja existe um registro com esse valor.\n")


# Confere se a referencia existe. Se o campo for opcional, aceita o valor nulo.
def referencia(cursor, consulta, leitor):
    while True:
        valor = leitor()
        if valor is None or existe(cursor, consulta, (valor,)):
            return valor
        print("Erro: registro nao cadastrado.\n")


# Funcoes de apresentacao no terminal

# Mostra o titulo centralizado para organizar as telas do programa.
def cabecalho(titulo):
    print("\n" + "=" * 50)
    print(titulo.center(50))
    print("=" * 50)


# Ajusta a exibicao de datas, listas e valores nulos para facilitar a leitura.
def formatar_valor(valor):
    if valor is None:
        return "Nao informado"
    if isinstance(valor, (date, datetime)):
        return valor.strftime("%d/%m/%Y")
    if isinstance(valor, list):
        return ", ".join(str(item) if item is not None else "Nao informado"
                         for item in valor) or "Lista vazia"
    if valor == "":
        return "(vazio)"
    return str(valor)


# Mostra os campos escolhidos na ordem definida, sem exibir a senha.
def exibir_registro(registro, campos, titulo=None):
    if titulo:
        print(f"\n{titulo}")
    for campo, rotulo in campos:
        print(f"  {rotulo:18}: {formatar_valor(registro.get(campo))}")
    print("-" * 50)


# Mostra os registros numerados e a quantidade total encontrada.
def exibir_registros(registros, campos):
    for indice, registro in enumerate(registros, start=1):
        exibir_registro(registro, campos, f"Registro {indice}")

    if not registros:
        print("\nNenhum registro encontrado.")
    print("\nTotal de registros:", len(registros))


# Campos de exibicao

CAMPOS_USUARIO = [
    ("cpf", "CPF"),
    ("nome", "Nome"),
    ("data_nascimento", "Data de nascimento"),
    ("email", "E-mails"),
    ("telefone", "Telefones"),
    ("login", "Login")
]

CAMPOS_PROFESSOR = [
    ("mat_professor", "Matricula"),
    ("cpf", "CPF"),
    ("departamento", "Departamento"),
    ("formacao", "Formacao"),
    ("data_admissao", "Data de admissao"),
    ("tipo_jornada_trabalho", "Jornada"),
    ("salario", "Salario")
]

CAMPOS_TURMA = [
    ("id_turma", "ID da turma"),
    ("cod_disc", "Disciplina"),
    ("numero", "Numero"),
    ("ano", "Ano"),
    ("semestre", "Semestre")
]

CAMPOS_LECIONA = [
    ("id_turma", "ID da turma"),
    ("mat_professor", "Matricula")
]


# CRUD da tabela usuario
# O PostgreSQL aplica as regras de chave e os relacionamentos definidos no SQL.

# Reúne os dados do usuario, verificando o nome, o login e a senha.
def dados_usuario(cursor, atual=None):
    return {
        "nome": texto_obrigatorio("Nome: ", 100),
        "data_nascimento": data("Data de nascimento (AAAA-MM-DD): "),
        "email": lista("E-mails (separados por virgula): "),
        "telefone": lista("Telefones (separados por virgula): "),
        "login": chave_disponivel(cursor, LOGIN_USUARIO,
                                  lambda: texto("Login: ", 45),
                                  atual.get("login") if atual else None),
        "senha": ler_senha(atual.get("senha") if atual else None,
                            atualizando=atual is not None)
    }


# Lê e valida os dados do usuario antes de inserir no banco.
def cadastrar_usuario(cursor):
    cpf = chave_disponivel(cursor, CPF_USUARIO, lambda: ler_cpf("CPF: ", True))
    dados = dados_usuario(cursor)
    cursor.execute("""
        INSERT INTO universidade.usuario
        (cpf, nome, data_nascimento, email, telefone, login, senha)
        VALUES (%s, %s, %s::date, %s, %s, %s, %s)
    """, (cpf, dados["nome"], dados["data_nascimento"], dados["email"],
          dados["telefone"], dados["login"], dados["senha"]))
    return "Usuario cadastrado com sucesso!"


# Consulta e mostra os registros de usuarios em ordem de chave.
def listar_usuarios(cursor):
    cursor.execute("""
        SELECT cpf, nome, data_nascimento, email, telefone, login
        FROM universidade.usuario
        ORDER BY cpf
    """)
    exibir_registros(cursor.fetchall(), CAMPOS_USUARIO)


# Busca um registro de usuario pelo campo CPF e mostra os dados encontrados.
def buscar_usuario(cursor):
    cpf = ler_cpf("CPF do usuario: ", True)
    cursor.execute("""
        SELECT cpf, nome, data_nascimento, email, telefone, login
        FROM universidade.usuario
        WHERE cpf = %s
    """, (cpf,))
    registro = cursor.fetchone()
    if registro:
        exibir_registro(registro, CAMPOS_USUARIO, "Registro encontrado")
    else:
        print("\nUsuario nao encontrado.")


# Localiza o registro de usuario, mostra os dados atuais e salva as alteracoes.
def atualizar_usuario(cursor):
    # Busca os dados atuais antes de pedir as alteracoes.
    cpf = ler_cpf("CPF do usuario: ", True)
    cursor.execute("""
        SELECT cpf, nome, data_nascimento, email, telefone, login, senha
        FROM universidade.usuario
        WHERE cpf = %s
    """, (cpf,))
    atual = cursor.fetchone()
    if not atual:
        print("\nUsuario nao encontrado.")
        return

    exibir_registro(atual, CAMPOS_USUARIO, "Dados atuais")
    novo_cpf = chave_disponivel(cursor, CPF_USUARIO,
                                lambda: ler_cpf("Novo CPF (Enter para manter): "), cpf)
    if novo_cpf is None:
        novo_cpf = cpf
    dados = dados_usuario(cursor, atual)
    cursor.execute("""
        UPDATE universidade.usuario
        SET cpf = %s, nome = %s, data_nascimento = %s::date,
            email = %s, telefone = %s, login = %s, senha = %s
        WHERE cpf = %s
    """, (novo_cpf, dados["nome"], dados["data_nascimento"], dados["email"],
          dados["telefone"], dados["login"], dados["senha"], cpf))
    return "Usuario atualizado com sucesso!"


# Localiza o registro de usuario e so exclui depois da confirmacao.
def excluir_usuario(cursor):
    cpf = ler_cpf("CPF do usuario: ", True)
    cursor.execute("""
        SELECT cpf, nome, data_nascimento, email, telefone, login
        FROM universidade.usuario
        WHERE cpf = %s
    """, (cpf,))
    atual = cursor.fetchone()
    if not atual:
        print("\nUsuario nao encontrado.")
        return

    exibir_registro(atual, CAMPOS_USUARIO, "Registro a excluir")
    if not confirmar_exclusao():
        print("\nExclusao cancelada.")
        return

    cursor.execute("DELETE FROM universidade.usuario WHERE cpf = %s", (cpf,))
    return "Usuario excluido com sucesso!"


# CRUD da tabela professor

# Lê os dados do professor e verifica o CPF, o departamento e as demais restricoes de entrada.
def dados_professor(cursor, cpf_atual=None):
    while True:
        cpf = referencia(cursor, CPF_USUARIO,
                          lambda: ler_cpf("CPF de um usuario cadastrado: "))
        if cpf is None or cpf == cpf_atual or not existe(cursor, CPF_PROFESSOR, (cpf,)):
            break
        print("Erro: CPF ja associado a outro professor.\n")

    return {
        "cpf": cpf,
        "departamento": referencia(cursor, COD_DEPARTAMENTO,
                                   lambda: texto("Codigo do departamento: ", 5)),
        "formacao": escolha("Formacao", ["Graduação", "Especialização",
                                         "Mestrado", "Doutorado"]),
        "data_admissao": data("Data de admissao (AAAA-MM-DD): "),
        "tipo_jornada_trabalho": escolha("Jornada", ["20h", "40h", "DE"]),
        "salario": real("Salario: ")
    }


# Lê e valida os dados do professor antes de inserir no banco.
def cadastrar_professor(cursor):
    matricula = chave_disponivel(cursor, MATRICULA_PROFESSOR,
                                  lambda: texto_obrigatorio("Matricula do professor: ", 7))
    dados = dados_professor(cursor)
    cursor.execute("""
        INSERT INTO universidade.professor
        (mat_professor, cpf, departamento, formacao, data_admissao,
         tipo_jornada_trabalho, salario)
        VALUES (%s, %s, %s, %s::universidade.tipo_formacao,
                %s::date, %s::universidade.tipo_jornada, %s)
    """, (matricula, dados["cpf"], dados["departamento"], dados["formacao"],
          dados["data_admissao"], dados["tipo_jornada_trabalho"], dados["salario"]))
    return "Professor cadastrado com sucesso!"


# Consulta e mostra os registros de professores em ordem de chave.
def listar_professores(cursor):
    cursor.execute("""
        SELECT mat_professor, cpf, departamento, formacao,
               data_admissao, tipo_jornada_trabalho, salario
        FROM universidade.professor
        ORDER BY mat_professor
    """)
    exibir_registros(cursor.fetchall(), CAMPOS_PROFESSOR)


# Busca um registro de professor pelo campo matricula e mostra os dados encontrados.
def buscar_professor(cursor):
    matricula = texto_obrigatorio("Matricula do professor: ", 7)
    cursor.execute("""
        SELECT mat_professor, cpf, departamento, formacao,
               data_admissao, tipo_jornada_trabalho, salario
        FROM universidade.professor
        WHERE mat_professor = %s
    """, (matricula,))
    registro = cursor.fetchone()
    if registro:
        exibir_registro(registro, CAMPOS_PROFESSOR, "Registro encontrado")
    else:
        print("\nProfessor nao encontrado.")


# Localiza o registro de professor, mostra os dados atuais e salva as alteracoes.
def atualizar_professor(cursor):
    matricula = texto_obrigatorio("Matricula do professor: ", 7)
    cursor.execute("""
        SELECT mat_professor, cpf, departamento, formacao,
               data_admissao, tipo_jornada_trabalho, salario
        FROM universidade.professor
        WHERE mat_professor = %s
    """, (matricula,))
    atual = cursor.fetchone()
    if not atual:
        print("\nProfessor nao encontrado.")
        return

    exibir_registro(atual, CAMPOS_PROFESSOR, "Dados atuais")
    nova_matricula = chave_disponivel(cursor, MATRICULA_PROFESSOR,
                                       lambda: texto("Nova matricula (Enter para manter): ", 7),
                                       matricula) or matricula
    dados = dados_professor(cursor, atual["cpf"])
    cursor.execute("""
        UPDATE universidade.professor
        SET mat_professor = %s, cpf = %s, departamento = %s,
            formacao = %s::universidade.tipo_formacao, data_admissao = %s::date,
            tipo_jornada_trabalho = %s::universidade.tipo_jornada, salario = %s
        WHERE mat_professor = %s
    """, (nova_matricula, dados["cpf"], dados["departamento"], dados["formacao"],
          dados["data_admissao"], dados["tipo_jornada_trabalho"], dados["salario"],
          matricula))
    return "Professor atualizado com sucesso!"


# Localiza o registro de professor e so exclui depois da confirmacao.
def excluir_professor(cursor):
    matricula = texto_obrigatorio("Matricula do professor: ", 7)
    cursor.execute("""
        SELECT mat_professor, cpf, departamento, formacao,
               data_admissao, tipo_jornada_trabalho, salario
        FROM universidade.professor
        WHERE mat_professor = %s
    """, (matricula,))
    atual = cursor.fetchone()
    if not atual:
        print("\nProfessor nao encontrado.")
        return

    exibir_registro(atual, CAMPOS_PROFESSOR, "Registro a excluir")
    if not confirmar_exclusao():
        print("\nExclusao cancelada.")
        return

    cursor.execute(
        "DELETE FROM universidade.professor WHERE mat_professor = %s",
        (matricula,)
    )
    return "Professor excluido com sucesso!"


# CRUD da tabela turma

# Lê os dados da turma e confere a disciplina e a combinacao de ano e semestre.
def dados_turma(cursor):
    disciplina = referencia(cursor, COD_DISCIPLINA,
                             lambda: texto_obrigatorio("Codigo da disciplina: ", 8))
    numero = inteiro("Numero da turma: ")
    while True:
        ano = inteiro("Ano: ", -32768, 32767)
        semestre = inteiro("Semestre: ", -32768, 32767)
        # A chave estrangeira composta aceita valores nulos no modelo original.
        if ano is None or semestre is None or existe(cursor, PAR_SEMESTRE, (ano, semestre)):
            break
        print("Erro: ano e semestre nao cadastrados.\n")
    return {"cod_disc": disciplina, "numero": numero, "ano": ano, "semestre": semestre}


# Usa a sequencia original do PostgreSQL e pula os IDs que ja estao ocupados.
def proximo_id_turma(cursor):
    while True:
        cursor.execute("SELECT nextval('universidade.seq_turma') AS id_turma")
        id_turma = cursor.fetchone()["id_turma"]
        if id_turma > 2147483647:
            raise ValueError("Limite de IDs da turma atingido.")
        if not existe(cursor, ID_TURMA, (id_turma,)):
            return id_turma


# Cadastra a turma com o ID informado ou com um ID gerado pela sequencia.
def cadastrar_turma(cursor):
    id_turma = chave_disponivel(cursor, ID_TURMA,
                                lambda: inteiro("ID da turma (Enter para gerar automaticamente): "))
    dados = dados_turma(cursor)
    if id_turma is None:
        id_turma = proximo_id_turma(cursor)
    cursor.execute("""
        INSERT INTO universidade.turma (id_turma, cod_disc, numero, ano, semestre)
        VALUES (%s, %s, %s, %s, %s)
    """, (id_turma, dados["cod_disc"], dados["numero"], dados["ano"], dados["semestre"]))
    return f"Turma cadastrada com sucesso! ID: {id_turma}"


# Consulta e mostra os registros de turmas em ordem de chave.
def listar_turmas(cursor):
    cursor.execute("""
        SELECT id_turma, cod_disc, numero, ano, semestre
        FROM universidade.turma
        ORDER BY id_turma
    """)
    exibir_registros(cursor.fetchall(), CAMPOS_TURMA)


# Busca um registro de turma pelo campo ID e mostra os dados encontrados.
def buscar_turma(cursor):
    id_turma = inteiro_obrigatorio("ID da turma: ")
    cursor.execute("""
        SELECT id_turma, cod_disc, numero, ano, semestre
        FROM universidade.turma
        WHERE id_turma = %s
    """, (id_turma,))
    registro = cursor.fetchone()
    if registro:
        exibir_registro(registro, CAMPOS_TURMA, "Registro encontrado")
    else:
        print("\nTurma nao encontrada.")


# Localiza o registro de turma, mostra os dados atuais e salva as alteracoes.
def atualizar_turma(cursor):
    id_turma = inteiro_obrigatorio("ID da turma: ")
    cursor.execute("""
        SELECT id_turma, cod_disc, numero, ano, semestre
        FROM universidade.turma
        WHERE id_turma = %s
    """, (id_turma,))
    atual = cursor.fetchone()
    if not atual:
        print("\nTurma nao encontrada.")
        return

    exibir_registro(atual, CAMPOS_TURMA, "Dados atuais")
    novo_id = chave_disponivel(cursor, ID_TURMA,
                                lambda: inteiro("Novo ID da turma (Enter para manter): "), id_turma)
    if novo_id is None:
        novo_id = id_turma
    dados = dados_turma(cursor)
    cursor.execute("""
        UPDATE universidade.turma
        SET id_turma = %s, cod_disc = %s, numero = %s, ano = %s, semestre = %s
        WHERE id_turma = %s
    """, (novo_id, dados["cod_disc"], dados["numero"], dados["ano"],
          dados["semestre"], id_turma))
    return "Turma atualizada com sucesso!"


# Localiza o registro de turma e so exclui depois da confirmacao.
def excluir_turma(cursor):
    id_turma = inteiro_obrigatorio("ID da turma: ")
    cursor.execute("""
        SELECT id_turma, cod_disc, numero, ano, semestre
        FROM universidade.turma
        WHERE id_turma = %s
    """, (id_turma,))
    atual = cursor.fetchone()
    if not atual:
        print("\nTurma nao encontrada.")
        return

    exibir_registro(atual, CAMPOS_TURMA, "Registro a excluir")
    if not confirmar_exclusao():
        print("\nExclusao cancelada.")
        return

    cursor.execute("DELETE FROM universidade.turma WHERE id_turma = %s", (id_turma,))
    return "Turma excluida com sucesso!"


# CRUD da tabela leciona (chave primaria composta)

# Confere se a turma e o professor existem e insere a associacao sem repetir a chave composta.
def cadastrar_leciona(cursor):
    id_turma = referencia(cursor, ID_TURMA, lambda: inteiro_obrigatorio("ID da turma: "))
    while True:
        matricula = referencia(cursor, MATRICULA_PROFESSOR,
                               lambda: texto_obrigatorio("Matricula do professor: ", 7))
        if not existe(cursor, PAR_LECIONA, (id_turma, matricula)):
            break
        print("Erro: esse professor ja leciona nessa turma.\n")
    cursor.execute("""
        INSERT INTO universidade.leciona (id_turma, mat_professor)
        VALUES (%s, %s)
    """, (id_turma, matricula))
    return "Vinculo de leciona cadastrado com sucesso!"


# Consulta e mostra os registros de leciona em ordem de chave.
def listar_leciona(cursor):
    cursor.execute("""
        SELECT id_turma, mat_professor
        FROM universidade.leciona
        ORDER BY id_turma, mat_professor
    """)
    exibir_registros(cursor.fetchall(), CAMPOS_LECIONA)


# Busca um registro de leciona pelo campo ID da turma e matricula do professor e mostra os dados encontrados.
def buscar_leciona(cursor):
    id_turma = inteiro_obrigatorio("ID da turma: ")
    matricula = texto_obrigatorio("Matricula do professor: ", 7)
    cursor.execute("""
        SELECT id_turma, mat_professor
        FROM universidade.leciona
        WHERE id_turma = %s AND mat_professor = %s
    """, (id_turma, matricula))
    registro = cursor.fetchone()
    if registro:
        exibir_registro(registro, CAMPOS_LECIONA, "Registro encontrado")
    else:
        print("\nRegistro de leciona nao encontrado.")


# Localiza a associacao pelas duas chaves e verifica a nova combinacao antes de atualizar.
def atualizar_leciona(cursor):
    id_turma = inteiro_obrigatorio("ID atual da turma: ")
    matricula = texto_obrigatorio("Matricula atual do professor: ", 7)
    cursor.execute("""
        SELECT id_turma, mat_professor
        FROM universidade.leciona
        WHERE id_turma = %s AND mat_professor = %s
    """, (id_turma, matricula))
    atual = cursor.fetchone()
    if not atual:
        print("\nRegistro de leciona nao encontrado.")
        return

    exibir_registro(atual, CAMPOS_LECIONA, "Dados atuais")
    novo_id = referencia(cursor, ID_TURMA,
                          lambda: inteiro("Novo ID da turma (Enter para manter): "))
    if novo_id is None:
        novo_id = id_turma
    while True:
        nova_matricula = referencia(cursor, MATRICULA_PROFESSOR,
                                    lambda: texto("Nova matricula do professor (Enter para manter): ", 7)) or matricula
        if (novo_id, nova_matricula) == (id_turma, matricula) or not existe(cursor, PAR_LECIONA, (novo_id, nova_matricula)):
            break
        print("Erro: esse professor ja leciona nessa turma.\n")
    cursor.execute("""
        UPDATE universidade.leciona
        SET id_turma = %s, mat_professor = %s
        WHERE id_turma = %s AND mat_professor = %s
    """, (novo_id, nova_matricula, id_turma, matricula))
    return "Registro de leciona atualizado com sucesso!"


# Localiza o registro de leciona e so exclui depois da confirmacao.
def excluir_leciona(cursor):
    id_turma = inteiro_obrigatorio("ID da turma: ")
    matricula = texto_obrigatorio("Matricula do professor: ", 7)
    cursor.execute("""
        SELECT id_turma, mat_professor
        FROM universidade.leciona
        WHERE id_turma = %s AND mat_professor = %s
    """, (id_turma, matricula))
    atual = cursor.fetchone()
    if not atual:
        print("\nRegistro de leciona nao encontrado.")
        return

    exibir_registro(atual, CAMPOS_LECIONA, "Registro a excluir")
    if not confirmar_exclusao():
        print("\nExclusao cancelada.")
        return

    cursor.execute("""
        DELETE FROM universidade.leciona
        WHERE id_turma = %s AND mat_professor = %s
    """, (id_turma, matricula))
    return "Registro de leciona excluido com sucesso!"


# Menus

# Mostra as operacoes da tabela e controla o commit, o rollback e as mensagens de erro.
def menu(conexao, cursor, titulo, cadastrar, listar, buscar, atualizar, excluir):
    while True:
        cabecalho("TABELA: " + titulo.upper())
        print("1 - Cadastrar")
        print("2 - Listar")
        print("3 - Buscar")
        print("4 - Atualizar")
        print("5 - Excluir")
        print("0 - Voltar")
        try:
            opcao = ler("\nEscolha a operacao: ")
        except (KeyboardInterrupt, EOFError):
            print("\nVoltando ao menu principal.")
            break

        try:
            if opcao == "1":
                cabecalho("CADASTRAR - " + titulo.upper())
                print("Pressione Ctrl+C durante o preenchimento para cancelar.\n")
                mensagem = cadastrar(cursor)
                # Confirma a gravacao antes de informar sucesso.
                conexao.commit()
                if mensagem:
                    print("\n" + mensagem)
            elif opcao == "2":
                cabecalho("LISTAR - " + titulo.upper())
                listar(cursor)
                conexao.commit()
            elif opcao == "3":
                cabecalho("BUSCAR - " + titulo.upper())
                print("Pressione Ctrl+C durante o preenchimento para cancelar.\n")
                buscar(cursor)
                conexao.commit()
            elif opcao == "4":
                cabecalho("ATUALIZAR - " + titulo.upper())
                print("Pressione Ctrl+C durante o preenchimento para cancelar.")
                print("Campos opcionais vazios ficam nulos, salvo onde indicado.\n")
                mensagem = atualizar(cursor)
                # Confirma a gravacao antes de informar sucesso.
                conexao.commit()
                if mensagem:
                    print("\n" + mensagem)
            elif opcao == "5":
                cabecalho("EXCLUIR - " + titulo.upper())
                print("Pressione Ctrl+C durante o preenchimento para cancelar.\n")
                mensagem = excluir(cursor)
                # Confirma a gravacao antes de informar sucesso.
                conexao.commit()
                if mensagem:
                    print("\n" + mensagem)
            elif opcao == "0":
                break
            else:
                print("\nOpcao invalida.")
        except (KeyboardInterrupt, EOFError):
            # Desfaz o que ainda nao foi confirmado.
            conexao.rollback()
            print("\nOperacao interrompida. Alteracoes pendentes desfeitas.")
            print("Se a confirmacao ja tiver iniciado, confira os dados.")
        except ValueError as erro:
            conexao.rollback()
            print("\nEntrada invalida:", erro)
        except psycopg.errors.UniqueViolation:
            conexao.rollback()
            print("\nErro: chave ou valor unico ja cadastrado.")
        except psycopg.errors.ForeignKeyViolation:
            conexao.rollback()
            print("\nErro: verifique os registros relacionados no banco.")
        except psycopg.Error as erro:
            conexao.rollback()
            print("\nErro do PostgreSQL:", erro)


# Abre a conexao com o PostgreSQL da AWS e direciona o usuario para o menu escolhido.
def main():
    cabecalho("SISTEMA UNIVERSIDADE - POSTGRESQL")
    try:
        # O endereco pode vir da variavel PGHOST ou ser digitado.
        host = getenv("PGHOST") or texto_obrigatorio("Host do PostgreSQL da AWS: ")
        # Lê as configuracoes da conexao, usando os valores padrao se nao forem definidas.
        porta = int(getenv("PGPORT") or "5432")
        if not 1 <= porta <= 65535:
            raise ValueError
        # Solicita o banco e o usuario quando nao estao definidos no ambiente.
        banco = getenv("PGDATABASE") or texto("Banco (Enter para universidade): ") or "universidade"
        usuario = getenv("PGUSER") or texto("Usuario (Enter para postgres): ") or "postgres"
        senha = getpass(f"Digite a senha do usuario '{usuario}': ")
    except ValueError:
        print("\nErro: PGPORT deve conter um numero inteiro entre 1 e 65535.")
        return
    except (KeyboardInterrupt, EOFError):
        print("\n\nPrograma encerrado.")
        return

    try:
        with psycopg.connect(
            host=host,
            port=porta,
            dbname=banco,
            user=usuario,
            password=senha,
            sslmode="require",
            connect_timeout=10,
            row_factory=dict_row
        ) as conexao:
            print("\nConexao realizada com sucesso!")

            with conexao.cursor() as cursor:
                while True:
                    cabecalho("MENU PRINCIPAL - POSTGRESQL")
                    print("1 - Usuario")
                    print("2 - Professor")
                    print("3 - Turma")
                    print("4 - Leciona")
                    print("0 - Sair")
                    try:
                        opcao = input("\nEscolha a tabela: ").strip()
                    except (KeyboardInterrupt, EOFError):
                        print("\n\nPrograma encerrado.")
                        break

                    if opcao == "1":
                        menu(conexao, cursor, "Usuario", cadastrar_usuario,
                             listar_usuarios, buscar_usuario,
                             atualizar_usuario, excluir_usuario)
                    elif opcao == "2":
                        menu(conexao, cursor, "Professor", cadastrar_professor,
                             listar_professores, buscar_professor,
                             atualizar_professor, excluir_professor)
                    elif opcao == "3":
                        menu(conexao, cursor, "Turma", cadastrar_turma,
                             listar_turmas, buscar_turma,
                             atualizar_turma, excluir_turma)
                    elif opcao == "4":
                        menu(conexao, cursor, "Leciona", cadastrar_leciona,
                             listar_leciona, buscar_leciona,
                             atualizar_leciona, excluir_leciona)
                    elif opcao == "0":
                        print("\nPrograma encerrado.")
                        break
                    else:
                        print("\nOpcao invalida.")

    except psycopg.Error as erro:
        print("\nErro na conexao:", erro)


if __name__ == "__main__":
    main()
