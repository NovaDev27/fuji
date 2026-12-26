"""
fuji/idiomas/nomes.py — O nome em inglês de cada função da Fuji

O código da biblioteca está em português. Aqui cada nome ganha o par em
inglês, e os dois funcionam sempre, em qualquer idioma.
"""

import inspect

from . import EM_INGLES

# módulo em inglês -> arquivo em fuji/stdlib
MODULOS = {
    "finance": "financeiro", "robot": "robo", "units": "unidades", "control": "controle",
    "crypto": "criptografia", "cloud": "nuvem", "pins": "pinos", "validate": "validar",
}

# arquivo -> {nome em inglês: nome em português}
FUNCOES = {
    "controle": {"clamp": "limitar", "interpolate": "interpolar"},
    "criptografia": {
        "normalize": "normalizar", "hash_file": "hash_arquivo", "equal": "iguais", "sign": "assinar",
        "check_signature": "conferir_assinatura", "generate_key": "gerar_chave",
        "hash_password": "guardar_senha", "check_password": "conferir_senha",
        "merkle_root": "raiz_merkle", "merkle_proof": "prova_merkle",
        "check_merkle_proof": "conferir_prova_merkle", "encrypt": "cifrar", "decrypt": "decifrar",
        "encrypt_with_password": "cifrar_com_senha", "decrypt_with_password": "decifrar_com_senha",
        "generate_pair": "gerar_par", "sign_with_private": "assinar_com_privada",
        "check_with_public": "conferir_com_publica"},
    "financeiro": {
        "money": "dinheiro", "read_money": "ler_dinheiro", "cents": "centavos", "total": "somar",
        "rate": "taxa", "simple_interest": "juros_simples", "compound_interest": "juros_compostos",
        "total_cost": "cet", "late_fee": "atraso", "mask": "esconder", "pix_key": "chave_pix",
        "pix_code": "pix_copia_e_cola", "read_pix": "ler_pix", "holidays": "feriados",
        "is_business_day": "dia_util", "next_business_day": "proximo_dia_util",
        "add_business_days": "somar_dias_uteis", "business_days": "dias_uteis",
        "ledger": "razao", "open_ledger": "abrir_razao"},
    "json": {"canonical": "canonico"},
    "nuvem": {"server": "servidor", "response": "resposta", "fetch": "buscar", "send": "enviar",
              "secret": "segredo"},
    "pinos": {"output": "saida", "input": "entrada", "simulated": "simulado", "mode": "modo",
              "press": "apertar", "release": "soltar", "pause": "pausar", "time": "tempo",
              "state": "estado", "history": "historico", "close": "fechar"},
    "robo": {"robot": "robo", "check": "conferir", "MAX_SPEED": "VEL_MAX", "RANGE": "ALCANCE"},
    "serial": {"ports": "portas", "open": "abrir", "simulated": "simulado", "DEFAULT_BAUD": "BAUD_PADRAO"},
    "unidades": {"measure": "medida", "is_measure": "eh_medida", "sin": "sen", "arcsin": "arcsen",
                 "direction": "direcao", "arc": "arco", "mean": "media", "list": "lista"},
    "validar": {"positive_number": "numero_positivo", "min_length": "tamanho_minimo"},
}

# classe -> {nome em inglês: nome em português}, para métodos e atributos
MEMBROS = {
    "PID": {"reset": "zerar", "limits": "limites", "step": "passo"},
    "ParDeChaves": {"private": "privada", "public": "publica"},
    "Dinheiro": {"cents": "centavos", "currency": "moeda", "times": "vezes", "percent": "porcento",
                 "split": "dividir", "allocate": "repartir", "convert": "converter"},
    "Taxa": {"value": "valor", "period": "periodo", "to": "em"},
    "Razao": {"account": "conta", "has_account": "tem_conta", "post": "lancar", "transfer": "transferir",
              "reverse": "estornar", "balance": "saldo", "statement": "extrato",
              "trial_balance": "balancete", "seal": "selo", "check": "conferir"},
    "Pedido": {"method": "metodo", "path": "caminho", "params": "parametros", "query": "consulta",
               "headers": "cabecalhos", "body": "corpo"},
    "Resposta": {"kind": "tipo", "body": "corpo"},
    "Servidor": {"name": "nome", "port": "porta", "route": "rota", "require_key": "exigir_chave",
                 "every": "a_cada", "simulate": "simular", "open": "abrir",
                 "open_in_background": "abrir_ao_lado", "close": "fechar"},
    "_Dispositivo": {"close": "fechar"},
    "Saida": {"is_on": "ligado", "on": "ligar", "off": "desligar", "toggle": "alternar"},
    "Entrada": {"level": "nivel", "is_pressed": "apertado"},
    "PWM": {"value": "valor", "set": "definir", "on": "ligar", "off": "desligar"},
    "Servo": {"angle": "angulo", "move": "mover", "release": "soltar"},
    "Motor": {"speed": "velocidade", "forward": "frente", "backward": "re", "stop": "parar"},
    "Arena": {"width": "largura", "height": "altura", "wall": "parede", "box": "caixa", "target": "alvo"},
    "Robo": {"time": "tempo", "odometer": "odometro", "compass": "bussola", "distance": "distancia",
             "angle_to_target": "angulo_ate_alvo", "distance_to_target": "distancia_ate_alvo",
             "wheels": "rodas", "stop": "parar", "step": "passo", "summary": "resumo",
             "animate": "animar", "crashed": "bateu", "arrived": "chegou"},
    "Porta": {"name": "nome", "is_open": "aberta", "send": "enviar", "read_line": "ler_linha",
              "ask": "perguntar", "clear": "limpar", "close": "fechar"},
    "ArduinoSimulado": {"received": "recebidos"},
    "Medida": {"value": "valor", "unit": "unidade", "kind": "tipo", "to": "em", "value_in": "valor_em",
               "root": "raiz"},
}

# parâmetro em português -> em inglês, para chamar pelo nome: pins.pwm(18, frequency = 1000 Hz)
PARAMETROS = {
    "alvo": "target", "medido": "measured", "minimo": "minimum", "maximo": "maximum",
    "texto": "text", "caminho": "path", "mensagem": "message", "chave": "key", "assinatura": "signature",
    "tamanho": "size", "senha": "password", "guardada": "stored", "itens": "items", "indice": "index",
    "prova": "proof", "raiz": "root", "cifrado": "encrypted", "privada": "private", "publica": "public",
    "valor": "value", "moeda": "currency", "lista": "items", "numero": "number", "arredondar": "rounding",
    "partes": "parts", "pesos": "weights", "cotacao": "exchange_rate", "porcento": "percent",
    "periodo": "period", "taxa": "rate", "periodos": "periods", "taxa_cdi": "cdi_rate",
    "porcento_do_cdi": "percent_of_cdi", "dias_uteis": "business_days", "parcelas": "installments",
    "recebido": "received", "data": "date", "pagamentos": "payments", "multa": "fine",
    "juros_ao_mes": "monthly_interest", "dias": "days", "documento": "document", "nome": "name",
    "cidade": "city", "identificador": "id", "codigo": "code", "hoje": "today", "ano": "year",
    "quantos": "days", "de": "from_", "ate": "until", "tipo": "kind", "pode_negativo": "can_go_negative",
    "descricao": "description", "debitos": "debits", "creditos": "credits", "para": "to",
    "novo_id": "new_id", "motivo": "reason", "selo": "seal",
    "descartar_linha_cortada": "drop_cut_line", "metodo": "method", "funcao": "function",
    "variavel": "variable", "tempo": "time", "porta": "port", "pino": "pin", "resistor": "resistor",
    "frequencia": "frequency", "pulso_min": "pulse_min", "pulso_max": "pulse_max", "frente": "forward",
    "re": "backward", "ativar": "enable", "angulo": "angle", "velocidade": "speed", "largura": "width",
    "altura": "height", "arena_": "arena", "direcao": "heading", "esquerda": "left", "direita": "right",
    "espera": "wait", "tempo_limite": "timeout", "unidade": "unit", "raio": "radius",
}


def modulo(nome: str) -> str:
    """O arquivo do módulo: finance -> financeiro. Nome em português passa direto."""
    return MODULOS.get(nome, nome)


def modulo_no_idioma(nome: str) -> str:
    if EM_INGLES:
        for ingles, portugues in MODULOS.items():
            if portugues == nome:
                return ingles
    return nome


def _no_ingles(f, nome):
    """Nas mensagens em inglês, a função aparece com o nome em inglês."""
    if EM_INGLES and inspect.isfunction(f):
        f.__name__ = nome


def apelidar(modulo_: dict) -> None:
    """Dá os nomes em inglês a tudo que um módulo da biblioteca oferece."""
    arquivo = modulo_["__name__"].rsplit(".", 1)[-1]
    oferece = modulo_["MODULE"]
    for ingles, portugues in FUNCOES.get(arquivo, {}).items():
        oferece[ingles] = oferece[portugues]
        _no_ingles(oferece[portugues], ingles)
    for classe in list(modulo_.values()):
        if not inspect.isclass(classe) or classe.__module__ != modulo_["__name__"]:
            continue
        for ingles, portugues in MEMBROS.get(classe.__name__, {}).items():
            membro = classe.__dict__.get(portugues)
            if membro is None or inspect.ismemberdescriptor(membro):      # atributo de cada objeto
                membro = property(lambda o, n=portugues: getattr(o, n),
                                  lambda o, v, n=portugues: setattr(o, n, v))
            else:
                _no_ingles(membro, ingles)
            setattr(classe, ingles, membro)


def do_idioma(arquivo: str, nomes) -> list:
    """Os nomes de um módulo no idioma escolhido, sem o par do outro idioma."""
    pares = FUNCOES.get(arquivo, {})
    fora = set(pares.values()) if EM_INGLES else set(pares)
    return sorted(n for n in nomes if n not in fora)


def parametros(f, nomeados: dict) -> dict:
    """frequency = 1000 Hz -> frequencia = 1000 Hz, para as funções da biblioteca."""
    try:
        aceita = inspect.signature(f).parameters
    except (TypeError, ValueError):
        return nomeados
    par = {PARAMETROS[p]: p for p in aceita if p in PARAMETROS}
    return {par.get(n, n) if n not in aceita else n: v for n, v in nomeados.items()}


def parametro_no_idioma(nome: str) -> str:
    return PARAMETROS.get(nome, nome) if EM_INGLES else nome
