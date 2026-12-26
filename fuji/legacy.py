"""
fuji/legacy.py: the names Fuji used before version 2.0

Fuji's library was first written with Portuguese names. Programs from that time
still run: this file is the only place that knows the old names. They are never
shown in a message or suggested by a tip.
"""

import inspect

# old module name -> file in fuji/stdlib
MODULES = {
    "financeiro": "finance", "robo": "robot", "unidades": "units", "controle": "control",
    "criptografia": "crypto", "nuvem": "cloud", "pinos": "pins", "validar": "validate",
}

# file -> {old function name: current name}
FUNCTIONS = {
    "control": {"limitar": "clamp", "interpolar": "interpolate"},
    "crypto": {"normalizar": "normalize", "hash_arquivo": "hash_file", "iguais": "equal", "assinar":
        "sign", "conferir_assinatura": "check_signature", "gerar_chave": "generate_key",
        "guardar_senha": "hash_password", "conferir_senha": "check_password", "raiz_merkle":
        "merkle_root", "prova_merkle": "merkle_proof", "conferir_prova_merkle":
        "check_merkle_proof", "cifrar": "encrypt", "decifrar": "decrypt", "cifrar_com_senha":
        "encrypt_with_password", "decifrar_com_senha": "decrypt_with_password", "gerar_par":
        "generate_pair", "assinar_com_privada": "sign_with_private", "conferir_com_publica":
        "check_with_public"},
    "finance": {"dinheiro": "money", "ler_dinheiro": "read_money", "centavos": "cents", "somar":
        "total", "taxa": "rate", "juros_simples": "simple_interest", "juros_compostos":
        "compound_interest", "cet": "total_cost", "atraso": "late_fee", "esconder": "mask",
        "chave_pix": "pix_key", "pix_copia_e_cola": "pix_code", "ler_pix": "read_pix", "feriados":
        "holidays", "dia_util": "is_business_day", "proximo_dia_util": "next_business_day",
        "somar_dias_uteis": "add_business_days", "dias_uteis": "business_days", "razao": "ledger",
        "abrir_razao": "open_ledger"},
    "json": {"canonico": "canonical"},
    "cloud": {"servidor": "server", "resposta": "response", "buscar": "fetch", "enviar": "send",
        "segredo": "secret"},
    "pins": {"saida": "output", "entrada": "input", "simulado": "simulated", "modo": "mode",
        "apertar": "press", "soltar": "release", "pausar": "pause", "tempo": "time", "estado":
        "state", "historico": "history", "fechar": "close"},
    "robot": {"robo": "robot", "conferir": "check", "VEL_MAX": "MAX_SPEED", "ALCANCE": "RANGE"},
    "serial": {"portas": "ports", "abrir": "open", "simulado": "simulated", "BAUD_PADRAO":
        "DEFAULT_BAUD"},
    "units": {"medida": "measure", "eh_medida": "is_measure", "sen": "sin", "arcsen": "arcsin",
        "direcao": "direction", "arco": "arc", "media": "mean", "lista": "list"},
    "validate": {"numero_positivo": "positive_number", "tamanho_minimo": "min_length"},
}

# class -> {old method or attribute name: current name}
MEMBERS = {
    "PID": {"zerar": "reset", "limites": "limits", "passo": "step"},
    "KeyPair": {"privada": "private", "publica": "public"},
    "Money": {"centavos": "cents", "moeda": "currency", "vezes": "times", "porcento": "percent",
        "dividir": "split", "repartir": "allocate", "converter": "convert"},
    "Rate": {"valor": "value", "periodo": "period", "em": "to"},
    "Ledger": {"conta": "account", "tem_conta": "has_account", "lancar": "post", "transferir":
        "transfer", "estornar": "reverse", "saldo": "balance", "extrato": "statement", "balancete":
        "trial_balance", "selo": "seal", "conferir": "check"},
    "ServiceRequest": {"metodo": "method", "caminho": "path", "parametros": "params", "consulta":
        "query", "cabecalhos": "headers", "corpo": "body"},
    "Response": {"tipo": "kind", "corpo": "body"},
    "Server": {"nome": "name", "porta": "port", "rota": "route", "exigir_chave": "require_key",
        "a_cada": "every", "simular": "simulate", "abrir": "open", "abrir_ao_lado":
        "open_in_background", "fechar": "close"},
    "_Device": {"fechar": "close"},
    "Output": {"ligado": "is_on", "ligar": "on", "desligar": "off", "alternar": "toggle"},
    "Input": {"nivel": "level", "apertado": "is_pressed"},
    "PWM": {"valor": "value", "definir": "set", "ligar": "on", "desligar": "off"},
    "Servo": {"angulo": "angle", "mover": "move", "soltar": "release"},
    "Motor": {"velocidade": "speed", "frente": "forward", "re": "backward", "parar": "stop"},
    "Arena": {"largura": "width", "altura": "height", "parede": "wall", "caixa": "box", "alvo":
        "target"},
    "Robot": {"tempo": "time", "odometro": "odometer", "bussola": "compass", "distancia":
        "distance", "angulo_ate_alvo": "angle_to_target", "distancia_ate_alvo":
        "distance_to_target", "rodas": "wheels", "parar": "stop", "passo": "step", "resumo":
        "summary", "animar": "animate", "bateu": "crashed", "chegou": "arrived", "saturou":
        "saturated"},
    "Port": {"nome": "name", "aberta": "is_open", "enviar": "send", "ler_linha": "read_line",
        "perguntar": "ask", "limpar": "clear", "fechar": "close"},
    "SimulatedArduino": {"recebidos": "received"},
    "Measure": {"valor": "value", "unidade": "unit", "tipo": "kind", "em": "to", "valor_em":
        "value_in", "raiz": "root"},
}

# old parameter name -> current name, for calls like pins.pwm(18, frequency = 1000 Hz)
PARAMETERS = {
    "alvo": "target", "medido": "measured", "minimo": "minimum", "maximo": "maximum", "texto":
    "text", "caminho": "path", "mensagem": "message", "chave": "key", "assinatura": "signature",
    "tamanho": "size", "senha": "password", "guardada": "stored", "itens": "items", "indice":
    "index", "prova": "proof", "raiz": "root", "cifrado": "encrypted", "privada": "private",
    "publica": "public", "valor": "value", "moeda": "currency", "lista": "items", "numero":
    "number", "arredondar": "rounding", "partes": "parts", "pesos": "weights", "cotacao":
    "exchange_rate", "porcento": "percent", "periodo": "period", "taxa": "rate", "periodos":
    "periods", "taxa_cdi": "cdi_rate", "porcento_do_cdi": "percent_of_cdi", "dias_uteis":
    "business_days", "parcelas": "installments", "recebido": "received", "data": "date",
    "pagamentos": "payments", "multa": "fine", "juros_ao_mes": "monthly_interest", "dias":
    "days", "documento": "document", "nome": "name", "cidade": "city", "identificador": "id",
    "codigo": "code", "hoje": "today", "ano": "year", "quantos": "days", "de": "from_", "ate":
    "until", "tipo": "kind", "pode_negativo": "can_go_negative", "descricao": "description",
    "debitos": "debits", "creditos": "credits", "para": "to", "novo_id": "new_id", "motivo":
    "reason", "selo": "seal", "descartar_linha_cortada": "drop_cut_line", "metodo": "method",
    "funcao": "function", "variavel": "variable", "tempo": "time", "porta": "port", "pino":
    "pin", "frequencia": "frequency", "pulso_min": "pulse_min", "pulso_max": "pulse_max",
    "frente": "forward", "re": "backward", "ativar": "enable", "angulo": "angle", "velocidade":
    "speed", "largura": "width", "altura": "height", "arena_": "arena", "direcao": "heading",
    "esquerda": "left", "direita": "right", "espera": "wait", "tempo_limite": "timeout",
    "unidade": "unit", "raio": "radius",
}

# words of the language -> current word
WORDS = {"imut": "immut", "para": "for", "esperar": "expect", "em": "to"}

# attributes of values made by the interpreter (Result and the error of a catch)
ATTRIBUTES = {"valor": "value", "completo": "full"}

# units
UNITS = {"grau": "deg", "grau/s": "deg/s"}

# values that had another name in the library
HEALTH_PATH = "/saude"
SERIAL_COMMANDS = {"LER": "READ"}
RESISTOR = {"cima": "up", "baixo": "down"}
PAYMENT_FIELDS = {"data": "date", "valor": "value"}

# values that had another name in fuji.finance
ROUNDING = {"par": "even", "cima": "up", "truncar": "truncate"}
PERIODS = {"mes": "month", "mês": "month", "ano": "year", "dia util": "business day",
           "dia útil": "business day"}
ACCOUNT_KINDS = {"ativo": "asset", "passivo": "liability", "patrimonio": "equity",
                 "receita": "income", "despesa": "expense"}


def current_ledger_line(line):
    """A line of a ledger file written by 1.4 or 2.0, with the current field names."""
    if not isinstance(line, dict) or set(line) != {"anterior", "corpo", "selo"}:
        return line
    old = line["corpo"]
    if not isinstance(old, dict):
        return line
    if old.get("tipo") == "conta":
        body = {"type": "account", "name": old.get("nome"),
                "kind": ACCOUNT_KINDS.get(str(old.get("conta"))), "currency": old.get("moeda"),
                "can_go_negative": old.get("negativo")}
    elif isinstance(old.get("partidas"), list):
        body = {"type": "entry", "id": old.get("id"), "description": old.get("descricao"),
                "date": old.get("data"),
                "postings": [{"account": p.get("conta"), "cents": p.get("centavos")}
                             if isinstance(p, dict) else p for p in old["partidas"]]}
        if "estorna" in old:
            body["reverses"] = old["estorna"]
    else:
        return line
    return {"previous": line["anterior"], "body": body, "seal": line["selo"]}


def module(name: str) -> str:
    """The file of a module. A current name goes straight through."""
    return MODULES.get(name, name)


def add_old_names(namespace: dict) -> None:
    """Makes the old names work for everything a library module offers."""
    file = namespace["__name__"].rsplit(".", 1)[-1]
    offers = namespace["MODULE"]
    for old, name in FUNCTIONS.get(file, {}).items():
        offers[old] = offers[name]
    for cls in list(namespace.values()):
        if not inspect.isclass(cls) or cls.__module__ != namespace["__name__"]:
            continue
        for old, name in MEMBERS.get(cls.__name__, {}).items():
            member = cls.__dict__.get(name)
            if member is None or inspect.ismemberdescriptor(member):      # attribute of each object
                member = property(lambda o, n=name: getattr(o, n),
                                  lambda o, v, n=name: setattr(o, n, v))
            setattr(cls, old, member)


def current_names(names) -> list:
    """The names of a module without the old ones, for tips."""
    old = {n for pairs in FUNCTIONS.values() for n in pairs}
    return sorted(n for n in names if n not in old)


def params(f, named: dict) -> dict:
    """Named arguments of a library function, with old names changed to the current ones."""
    try:
        accepts = inspect.signature(f).parameters
    except (TypeError, ValueError):
        return named
    return {PARAMETERS[n] if n not in accepts and PARAMETERS.get(n) in accepts else n: v
            for n, v in named.items()}
