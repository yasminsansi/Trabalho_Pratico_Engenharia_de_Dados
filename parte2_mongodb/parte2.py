from datetime import datetime
from getpass import getpass

from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError, PyMongoError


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
def inteiro_obrigatorio(mensagem):
    return inteiro(mensagem, obrigatorio=True)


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


# Valida a data digitada e converte para datetime antes de salvar no MongoDB.
def data(mensagem):
    while True:
        valor = ler(mensagem)
        if not valor:
            return None
        try:
            return datetime.strptime(valor, "%Y-%m-%d")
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


# Verificacoes de chaves antes de salvar os dados

# Verifica se a chave esta disponivel, permitindo manter o valor atual na atualizacao.
def chave_disponivel(colecao, campo, leitor, atual=None):
    while True:
        valor = leitor()
        if valor is None or valor == atual:
            return valor
        if colecao.find_one({campo: valor}) is None:
            return valor
        print("Erro: ja existe um registro com esse valor.\n")


# Confere se a referencia existe. Se o campo for opcional, aceita o valor nulo.
def referencia(colecao, campo, leitor):
    while True:
        valor = leitor()
        if valor is None or colecao.find_one({campo: valor}) is not None:
            return valor
        print("Erro: registro nao cadastrado.\n")


# Gera o ID somando 1 ao maior ID existente. Se nao houver registros, inicia em 1.
# Esse metodo pode reutilizar IDs excluidos e foi pensado para uso individual.
def proximo_id(colecao, campo):
    ultimo = colecao.find_one(sort=[(campo, -1)])
    novo_id = ultimo[campo] + 1 if ultimo else 1
    if novo_id > 2147483647:
        raise ValueError("Limite de IDs da colecao atingido.")
    return novo_id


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
    if isinstance(valor, datetime):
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
    total = 0
    for registro in registros:
        total += 1
        exibir_registro(registro, campos, f"Registro {total}")

    if total == 0:
        print("\nNenhum registro encontrado.")
    print("\nTotal de registros:", total)


# Campos de exibicao

CAMPOS_USUARIO = [
    ("cpf", "CPF"),
    ("nome", "Nome"),
    ("data_nascimento", "Data de nascimento"),
    ("email", "E-mails"),
    ("telefone", "Telefones"),
    ("login", "Login")
]

CAMPOS_ESTUDANTE = [
    ("mat_estudante", "Matricula"),
    ("cpf", "CPF"),
    ("mc", "MC"),
    ("ano_ingresso", "Ano de ingresso")
]

CAMPOS_CURSO = [
    ("idcurso", "ID do curso"),
    ("nome", "Nome"),
    ("grau", "Grau"),
    ("turno", "Turno"),
    ("campus", "Campus"),
    ("nivel", "Nivel")
]

CAMPOS_VINCULO = [
    ("idvinculo", "ID do vinculo"),
    ("mat_estudante", "Matricula"),
    ("curso", "ID do curso"),
    ("data_entrada", "Data de entrada"),
    ("status", "Status"),
    ("data_saida", "Data de saida")
]


# CRUD de usuario

# Reúne os dados do usuario, verificando o nome, o login e a senha.
def dados_usuario(banco, cpf_atual=None):
    usuario_atual = banco.usuario.find_one({"cpf": cpf_atual}) if cpf_atual is not None else None
    return {
        "nome": texto_obrigatorio("Nome: ", 100),
        "data_nascimento": data("Data de nascimento (AAAA-MM-DD): "),
        "email": lista("E-mails (separados por virgula): "),
        "telefone": lista("Telefones (separados por virgula): "),
        "login": chave_disponivel(banco.usuario, "login",
                                  lambda: texto("Login: ", 45),
                                  usuario_atual.get("login") if usuario_atual else None),
        "senha": ler_senha(usuario_atual.get("senha") if usuario_atual else None,
                            atualizando=usuario_atual is not None)
    }


# Lê e valida os dados do usuario antes de inserir no banco.
def cadastrar_usuario(banco):
    cpf = chave_disponivel(banco.usuario, "cpf",
                           lambda: ler_cpf("CPF: ", True))
    dados = dados_usuario(banco)
    dados["cpf"] = cpf
    banco.usuario.insert_one(dados)
    print("\nUsuario cadastrado com sucesso!")


# Consulta e mostra os registros de usuarios em ordem de chave.
def listar_usuarios(banco):
    registros = banco.usuario.find({}, {"_id": 0, "senha": 0}).sort("cpf", 1)
    exibir_registros(registros, CAMPOS_USUARIO)


# Busca um registro de usuario pelo campo CPF e mostra os dados encontrados.
def buscar_usuario(banco):
    cpf = ler_cpf("CPF do usuario: ", True)
    registro = banco.usuario.find_one({"cpf": cpf}, {"_id": 0, "senha": 0})
    if registro:
        exibir_registro(registro, CAMPOS_USUARIO, "Registro encontrado")
    else:
        print("\nUsuario nao encontrado.")


# Mostra os dados atuais, atualiza o usuario e propaga a mudanca de CPF para as referencias.
def atualizar_usuario(banco):
    # Busca os dados atuais antes de pedir as alteracoes.
    cpf = referencia(banco.usuario, "cpf",
                     lambda: ler_cpf("CPF do usuario: ", True))
    atual = banco.usuario.find_one({"cpf": cpf}, {"_id": 0, "senha": 0})
    exibir_registro(atual, CAMPOS_USUARIO, "Dados atuais")

    novo_cpf = chave_disponivel(banco.usuario, "cpf",
                                lambda: ler_cpf("Novo CPF (Enter para manter): "), cpf)
    if novo_cpf is None:
        novo_cpf = cpf
    dados = dados_usuario(banco, cpf)
    dados["cpf"] = novo_cpf
    banco.usuario.update_one({"cpf": cpf}, {"$set": dados})

    # Atualiza as referencias (ON UPDATE CASCADE).
    if novo_cpf != cpf:
        banco.professor.update_many({"cpf": cpf}, {"$set": {"cpf": novo_cpf}})
        banco.estudante.update_many({"cpf": cpf}, {"$set": {"cpf": novo_cpf}})

    print("\nUsuario atualizado com sucesso!")


# Exclui o usuario apos confirmacao e deixa os CPFs relacionados nulos.
def excluir_usuario(banco):
    cpf = referencia(banco.usuario, "cpf",
                     lambda: ler_cpf("CPF do usuario: ", True))
    atual = banco.usuario.find_one({"cpf": cpf}, {"_id": 0, "senha": 0})
    exibir_registro(atual, CAMPOS_USUARIO, "Registro a excluir")

    if not confirmar_exclusao():
        print("\nExclusao cancelada.")
        return

    # Mantem os registros relacionados com referencia nula (ON DELETE SET NULL).
    banco.professor.update_many({"cpf": cpf}, {"$set": {"cpf": None}})
    banco.estudante.update_many({"cpf": cpf}, {"$set": {"cpf": None}})
    banco.usuario.delete_one({"cpf": cpf})
    print("\nUsuario excluido com sucesso!")


# CRUD de estudante

# Lê os dados do estudante e confere se o CPF informado existe e esta disponivel.
def dados_estudante(banco, matricula_atual=None):
    while True:
        cpf = referencia(banco.usuario, "cpf",
                         lambda: ler_cpf("CPF de um usuario cadastrado: "))
        if cpf is None:
            break
        estudante = banco.estudante.find_one({"cpf": cpf})
        if estudante is None or estudante["mat_estudante"] == matricula_atual:
            break
        print("Erro: CPF ja associado a outro estudante.\n")

    return {
        "cpf": cpf,
        "mc": inteiro("MC (inteiro): ", -99, 99),
        "ano_ingresso": inteiro("Ano de ingresso: ")
    }


# Lê e valida os dados do estudante antes de inserir no banco.
def cadastrar_estudante(banco):
    matricula = chave_disponivel(banco.estudante, "mat_estudante",
                                 lambda: texto_obrigatorio("Matricula do estudante: ", 7))
    dados = dados_estudante(banco)
    dados["mat_estudante"] = matricula
    banco.estudante.insert_one(dados)
    print("\nEstudante cadastrado com sucesso!")


# Consulta e mostra os registros de estudantes em ordem de chave.
def listar_estudantes(banco):
    registros = banco.estudante.find({}, {"_id": 0}).sort("mat_estudante", 1)
    exibir_registros(registros, CAMPOS_ESTUDANTE)


# Busca um registro de estudante pelo campo matricula e mostra os dados encontrados.
def buscar_estudante(banco):
    matricula = texto_obrigatorio("Matricula do estudante: ", 7)
    registro = banco.estudante.find_one({"mat_estudante": matricula}, {"_id": 0})
    if registro:
        exibir_registro(registro, CAMPOS_ESTUDANTE, "Registro encontrado")
    else:
        print("\nEstudante nao encontrado.")


# Atualiza o estudante e propaga a nova matricula para vinculo, plano e cursa.
def atualizar_estudante(banco):
    matricula = referencia(banco.estudante, "mat_estudante",
                           lambda: texto_obrigatorio("Matricula do estudante: ", 7))
    atual = banco.estudante.find_one({"mat_estudante": matricula}, {"_id": 0})
    exibir_registro(atual, CAMPOS_ESTUDANTE, "Dados atuais")

    nova_matricula = chave_disponivel(banco.estudante, "mat_estudante",
                                      lambda: texto("Nova matricula (Enter para manter): ", 7),
                                      matricula) or matricula
    dados = dados_estudante(banco, matricula)
    dados["mat_estudante"] = nova_matricula
    banco.estudante.update_one({"mat_estudante": matricula}, {"$set": dados})

    # Atualiza as referencias (ON UPDATE CASCADE).
    if nova_matricula != matricula:
        banco.vinculo.update_many({"mat_estudante": matricula}, {"$set": {"mat_estudante": nova_matricula}})
        banco.plano.update_many({"mat_estudante": matricula}, {"$set": {"mat_estudante": nova_matricula}})
        banco.cursa.update_many({"mat_estudante": matricula}, {"$set": {"mat_estudante": nova_matricula}})

    print("\nEstudante atualizado com sucesso!")


# Verifica se existe plano e, se a exclusao for permitida, trata os vinculos e os registros de cursa.
def excluir_estudante(banco):
    matricula = referencia(banco.estudante, "mat_estudante",
                           lambda: texto_obrigatorio("Matricula do estudante: ", 7))

    # Plano usa a matricula na chave primaria, que nao pode ser nula.
    if banco.plano.find_one({"mat_estudante": matricula}) is not None:
        print("\nNao e possivel excluir: o estudante possui plano cadastrado.")
        return

    atual = banco.estudante.find_one({"mat_estudante": matricula}, {"_id": 0})
    exibir_registro(atual, CAMPOS_ESTUDANTE, "Registro a excluir")

    if not confirmar_exclusao():
        print("\nExclusao cancelada.")
        return

    # Vinculo: ON DELETE SET NULL; cursa: ON DELETE CASCADE.
    banco.vinculo.update_many({"mat_estudante": matricula}, {"$set": {"mat_estudante": None}})
    banco.cursa.delete_many({"mat_estudante": matricula})
    banco.estudante.delete_one({"mat_estudante": matricula})
    print("\nEstudante excluido com sucesso!")


# CRUD de curso

# Lê os dados do curso e verifica os campos obrigatorios e os valores de dominio.
def dados_curso():
    return {
        "nome": texto_obrigatorio("Nome do curso: ", 100),
        "grau": escolha("Grau", ["Bacharelado", "Licenciatura Plena"]),
        "turno": escolha("Turno", ["Matutino", "Vespertino", "Noturno",
                                   "Turno Indefinido"], obrigatorio=True),
        "campus": texto("Campus: ", 100),
        "nivel": escolha("Nivel", ["Graduação", "Mestrado", "Doutorado", "Lato"])
    }


# Lê os dados do curso, gera o ID e insere o documento na colecao.
def cadastrar_curso(banco):
    dados = dados_curso()
    dados["idcurso"] = proximo_id(banco.curso, "idcurso")
    banco.curso.insert_one(dados)
    print("\nCurso cadastrado com sucesso! ID:", dados["idcurso"])


# Consulta e mostra os registros de cursos em ordem de chave.
def listar_cursos(banco):
    registros = banco.curso.find({}, {"_id": 0}).sort("idcurso", 1)
    exibir_registros(registros, CAMPOS_CURSO)


# Busca um registro de curso pelo campo ID e mostra os dados encontrados.
def buscar_curso(banco):
    idcurso = inteiro_obrigatorio("ID do curso: ")
    registro = banco.curso.find_one({"idcurso": idcurso}, {"_id": 0})
    if registro:
        exibir_registro(registro, CAMPOS_CURSO, "Registro encontrado")
    else:
        print("\nCurso nao encontrado.")


# Atualiza o curso e altera as referencias em vinculo quando o ID muda.
def atualizar_curso(banco):
    idcurso = referencia(banco.curso, "idcurso",
                         lambda: inteiro_obrigatorio("ID do curso: "))
    atual = banco.curso.find_one({"idcurso": idcurso}, {"_id": 0})
    exibir_registro(atual, CAMPOS_CURSO, "Dados atuais")

    novo_id = chave_disponivel(banco.curso, "idcurso",
                               lambda: inteiro("Novo ID (Enter para manter): "), idcurso)
    if novo_id is None:
        novo_id = idcurso
    dados = dados_curso()
    dados["idcurso"] = novo_id
    banco.curso.update_one({"idcurso": idcurso}, {"$set": dados})

    # Atualiza as referencias (ON UPDATE CASCADE).
    if novo_id != idcurso:
        banco.vinculo.update_many({"curso": idcurso}, {"$set": {"curso": novo_id}})

    print("\nCurso atualizado com sucesso!")


# Exclui o curso apos confirmacao e deixa as referencias em vinculo nulas.
def excluir_curso(banco):
    idcurso = referencia(banco.curso, "idcurso",
                         lambda: inteiro_obrigatorio("ID do curso: "))
    atual = banco.curso.find_one({"idcurso": idcurso}, {"_id": 0})
    exibir_registro(atual, CAMPOS_CURSO, "Registro a excluir")

    if not confirmar_exclusao():
        print("\nExclusao cancelada.")
        return

    # Mantem os registros relacionados com referencia nula (ON DELETE SET NULL).
    banco.vinculo.update_many({"curso": idcurso}, {"$set": {"curso": None}})
    banco.curso.delete_one({"idcurso": idcurso})
    print("\nCurso excluido com sucesso!")


# CRUD de vinculo

# Lê os dados do vinculo e verifica se o estudante e o curso informados existem.
def dados_vinculo(banco):
    matricula = referencia(banco.estudante, "mat_estudante",
                           lambda: texto("Matricula do estudante: ", 7))
    curso = referencia(banco.curso, "idcurso", lambda: inteiro("ID do curso: "))

    return {
        "mat_estudante": matricula,
        "curso": curso,
        "data_entrada": data("Data de entrada (AAAA-MM-DD): "),
        "status": escolha("Status", ["Ativo", "Cancelada", "Formando", "Graduado"]),
        "data_saida": data("Data de saida (AAAA-MM-DD): ")
    }


# Lê os dados do vinculo, gera o ID e salva o documento na colecao.
def cadastrar_vinculo(banco):
    dados = dados_vinculo(banco)
    dados["idvinculo"] = proximo_id(banco.vinculo, "idvinculo")
    banco.vinculo.insert_one(dados)
    print("\nVinculo cadastrado com sucesso! ID:", dados["idvinculo"])


# Consulta e mostra os registros de vinculos em ordem de chave.
def listar_vinculos(banco):
    registros = banco.vinculo.find({}, {"_id": 0}).sort("idvinculo", 1)
    exibir_registros(registros, CAMPOS_VINCULO)


# Busca um registro de vinculo pelo campo ID e mostra os dados encontrados.
def buscar_vinculo(banco):
    idvinculo = inteiro_obrigatorio("ID do vinculo: ")
    registro = banco.vinculo.find_one({"idvinculo": idvinculo}, {"_id": 0})
    if registro:
        exibir_registro(registro, CAMPOS_VINCULO, "Registro encontrado")
    else:
        print("\nVinculo nao encontrado.")


# Localiza o registro de vinculo, mostra os dados atuais e salva as alteracoes.
def atualizar_vinculo(banco):
    idvinculo = referencia(banco.vinculo, "idvinculo",
                           lambda: inteiro_obrigatorio("ID do vinculo: "))
    atual = banco.vinculo.find_one({"idvinculo": idvinculo}, {"_id": 0})
    exibir_registro(atual, CAMPOS_VINCULO, "Dados atuais")

    novo_id = chave_disponivel(banco.vinculo, "idvinculo",
                               lambda: inteiro("Novo ID (Enter para manter): "), idvinculo)
    if novo_id is None:
        novo_id = idvinculo
    dados = dados_vinculo(banco)
    dados["idvinculo"] = novo_id
    banco.vinculo.update_one({"idvinculo": idvinculo}, {"$set": dados})
    print("\nVinculo atualizado com sucesso!")


# Localiza o registro de vinculo e so exclui depois da confirmacao.
def excluir_vinculo(banco):
    idvinculo = referencia(banco.vinculo, "idvinculo",
                           lambda: inteiro_obrigatorio("ID do vinculo: "))
    atual = banco.vinculo.find_one({"idvinculo": idvinculo}, {"_id": 0})
    exibir_registro(atual, CAMPOS_VINCULO, "Registro a excluir")

    if not confirmar_exclusao():
        print("\nExclusao cancelada.")
        return

    resultado = banco.vinculo.delete_one({"idvinculo": idvinculo})
    if resultado.deleted_count == 1:
        print("\nVinculo excluido com sucesso!")
    else:
        print("\nVinculo nao encontrado.")


# Menus

# Mostra as operacoes da colecao e trata erros ou cancelamentos durante a execucao.
def menu(banco, titulo, cadastrar, listar, buscar, atualizar, excluir):
    while True:
        cabecalho("COLECAO: " + titulo.upper())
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
                cadastrar(banco)
            elif opcao == "2":
                cabecalho("LISTAR - " + titulo.upper())
                listar(banco)
            elif opcao == "3":
                cabecalho("BUSCAR - " + titulo.upper())
                print("Pressione Ctrl+C durante o preenchimento para cancelar.\n")
                buscar(banco)
            elif opcao == "4":
                cabecalho("ATUALIZAR - " + titulo.upper())
                print("Pressione Ctrl+C durante o preenchimento para cancelar.")
                print("Campos opcionais vazios ficam nulos, salvo onde indicado.\n")
                atualizar(banco)
            elif opcao == "5":
                cabecalho("EXCLUIR - " + titulo.upper())
                print("Pressione Ctrl+C durante o preenchimento para cancelar.\n")
                excluir(banco)
            elif opcao == "0":
                break
            else:
                print("\nOpcao invalida.")
        except (KeyboardInterrupt, EOFError):
            # O MongoDB deste trabalho nao usa transacoes entre colecoes.
            print("\nOperacao interrompida.")
            print("Se a gravacao ja tiver iniciado, confira os dados antes de repetir.")
        except ValueError as erro:
            print("\nEntrada invalida:", erro)
        except DuplicateKeyError as erro:
            campos = (erro.details or {}).get("keyPattern", {})
            print("\nErro: ja existe um registro com essa chave.")
            if campos:
                print("Campos da chave:", ", ".join(campos))
            print("Se a operacao envolver varias colecoes, confira os dados antes de repetir.")
        except PyMongoError as erro:
            if getattr(erro, "code", None) == 121:
                print("\nErro: os dados nao respeitam as regras da colecao.")
            else:
                print("\nErro do MongoDB:", erro)
            print("Se a operacao envolver varias colecoes, confira os dados antes de repetir.")


# Abre a conexao com o MongoDB e direciona o usuario para o menu escolhido.
def main():
    cabecalho("SISTEMA UNIVERSIDADE - MONGODB")
    try:
        # Lê as configuracoes da conexao, permitindo manter os valores padrao.
        host = texto("Host (Enter para 127.0.0.1): ") or "127.0.0.1"
        porta = inteiro("Porta (Enter para 27017): ", 1, 65535)
        if porta is None:
            porta = 27017
        usuario = texto("Usuario (Enter para crud): ") or "crud"
        autenticacao = texto("Banco de autenticacao (Enter para universidade): ") or "universidade"
        senha = getpass(f"Digite a senha do usuario '{usuario}': ")
    except (KeyboardInterrupt, EOFError):
        print("\n\nPrograma encerrado.")
        return

    try:
        with MongoClient(
            host=host,
            port=porta,
            username=usuario,
            password=senha,
            authSource=autenticacao,
            serverSelectionTimeoutMS=5000
        ) as conexao:
            banco = conexao["universidade"]
            banco.list_collection_names()
            print("\nConexao realizada com sucesso!")

            while True:
                cabecalho("MENU PRINCIPAL - MONGODB")
                print("1 - Usuario")
                print("2 - Estudante")
                print("3 - Vinculo")
                print("4 - Curso")
                print("0 - Sair")
                try:
                    opcao = input("\nEscolha a colecao: ").strip()
                except (KeyboardInterrupt, EOFError):
                    print("\n\nPrograma encerrado.")
                    break

                if opcao == "1":
                    menu(banco, "Usuario", cadastrar_usuario, listar_usuarios,
                         buscar_usuario, atualizar_usuario, excluir_usuario)
                elif opcao == "2":
                    menu(banco, "Estudante", cadastrar_estudante, listar_estudantes,
                         buscar_estudante, atualizar_estudante, excluir_estudante)
                elif opcao == "3":
                    menu(banco, "Vinculo", cadastrar_vinculo, listar_vinculos,
                         buscar_vinculo, atualizar_vinculo, excluir_vinculo)
                elif opcao == "4":
                    menu(banco, "Curso", cadastrar_curso, listar_cursos,
                         buscar_curso, atualizar_curso, excluir_curso)
                elif opcao == "0":
                    print("\nPrograma encerrado.")
                    break
                else:
                    print("\nOpcao invalida.")

    except PyMongoError as erro:
        print("\nErro ao conectar:", erro)


if __name__ == "__main__":
    main()
