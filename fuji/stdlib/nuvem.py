"""
fuji/stdlib/nuvem.py — Serviço na nuvem: a porta de entrada de um programa Fuji

Um programa Fuji que atende pedidos pela rede (HTTP + JSON), pronto pra rodar no
computador ou num serviço de nuvem que aceite contêiner:

    import fuji.nuvem as nuvem

    let app = nuvem.servidor("estufa")

    fn ler(pedido) {
        return {"sensor": pedido.parametros.get("id"), "temperatura": 24.5}
    }
    app.rota("GET", "/sensores/:id", ler)

    print(app.simular("GET", "/sensores/7").corpo)   // testa sem abrir porta
    app.abrir()                                       // atende até o Ctrl+C

O que a função da rota devolve vira a resposta:
  dicionário, lista, número, bool -> JSON, 200     Ok(valor)  -> 200 com o valor
  texto                           -> texto, 200    Err(texto) -> 400 {"erro": texto}
  null                            -> 204, vazio    nuvem.resposta(404, ...) -> o que você quiser

O outro lado (robô, relógio, sensor) fala com o serviço por nuvem.buscar(url) e
nuvem.enviar(url, valor), que devolvem Ok(valor) ou Err(motivo).

Decisões de segurança:
  - sem a variável PORT (a que os serviços de nuvem definem), só este
    computador alcança o serviço (127.0.0.1);
  - corpo do pedido limitado (1 MB) e conexão parada é derrubada (15 s);
  - erro dentro da rota vai pro log, e quem chamou só vê "erro interno";
  - o log não guarda o corpo, a consulta nem a chave;
  - as rotas (e as tarefas de a_cada) rodam uma de cada vez: duas pessoas ao mesmo tempo não estragam
    o mesmo dicionário.

Não faz HTTPS sozinho: na nuvem, quem faz é o serviço, na frente dele. Também
não guarda nada: a memória some quando o serviço reinicia (use fuji.db).
"""

import datetime as _dt
import hmac as _hmac
import json as _json
import os as _os
import signal as _signal
import sys as _sys
import threading as _threading
import time as _time
from urllib import error as _uerror, parse as _uparse, request as _urequest

from ..idiomas import chaves as _chaves, t as _t
from ..idiomas.nomes import apelidar as _apelidar
from fuji.bridges.python_bridge import fuji_to_py, py_to_fuji
from fuji.interpreter import FujiErr, FujiFunction, FujiOk, mostrar_dentro as _mostrar, nome_do_tipo

METODOS = ("GET", "POST", "PUT", "PATCH", "DELETE")
MAX_CORPO = 1_000_000          # bytes
MAX_RESPOSTA = 10_000_000      # bytes que buscar/enviar aceitam ler
MAX_CONEXOES = 64
FILA = 128                     # quem chegou e ainda não foi atendido (o padrão do Python, 5, derruba gente)
ESPERA_CONEXAO = 15            # segundos sem mandar nada
ESPERA_CLIENTE = 30
PORTA_PADRAO = 8080
MIN_CHAVE = 16
_LOCAIS = ("localhost", "127.0.0.1", "::1")


def _erro(*linhas):
    corpo = "\n".join(f"║  {l}" for l in linhas)
    return RuntimeError(
        _t("\n"
           "╔══ ERRO FUJI — Nuvem ══════════════════════\n"
           "{0}\n"
           "╚═══════════════════════════════════════════", corpo)
    )


# ── JSON dos dois lados ─────────────────────────────────────────────────────

def _para_json(valor):
    """Texto JSON do valor, ou erro que diz o que não cabe (medida, função...)."""
    if isinstance(valor, (FujiOk, FujiErr)):
        raise _erro(_t("Ok/Err não vai dentro da resposta: devolva o Ok ou o Err inteiro, ou só o "
                       "valor dele."))
    try:
        return _json.dumps(fuji_to_py(valor), ensure_ascii=False, allow_nan=False)
    except (TypeError, ValueError):
        raise _erro(_t("Não dá pra mandar {0} como JSON.", _mostrar(valor)),
                    _t("Vai texto, número, bool, null, lista e dicionário."),
                    _t('Medida vai como número ou texto: v.em("m/s")  ou  str(v)')) from None


def _ler_json(texto):
    try:
        return FujiOk(py_to_fuji(_json.loads(texto)))
    except (ValueError, RecursionError):
        return FujiErr(_t("o corpo não é um JSON válido"))


# ── Pedido e resposta ───────────────────────────────────────────────────────

class Pedido:
    """O que chegou: metodo, caminho, parametros, consulta, cabecalhos, corpo e json()."""

    __slots__ = ("metodo", "caminho", "parametros", "consulta", "cabecalhos", "corpo")

    def __init__(self, metodo, caminho, parametros, consulta, cabecalhos, corpo):
        self.metodo = metodo
        self.caminho = caminho
        self.parametros = parametros     # {"id": "7"} de /sensores/:id
        self.consulta = consulta         # {"dia": "hoje"} de ?dia=hoje
        self.cabecalhos = cabecalhos     # nomes em minúsculas
        self.corpo = corpo               # texto

    def json(self):
        """Ok(valor) do corpo, ou Err(motivo)."""
        if not self.corpo.strip():
            return FujiErr(_t("o pedido veio sem corpo"))
        return _ler_json(self.corpo)

    def __repr__(self):
        return _t("Pedido({0} {1})", self.metodo, self.caminho)


class Resposta:
    """status (número), tipo ("json", "texto" ou "html") e corpo (texto)."""

    __slots__ = ("status", "tipo", "corpo")
    _TIPOS = {"json": "application/json; charset=utf-8",
              "texto": "text/plain; charset=utf-8",
              "text": "text/plain; charset=utf-8",
              "html": "text/html; charset=utf-8"}

    def __init__(self, status, tipo, corpo):
        self.status = status
        self.tipo = tipo
        self.corpo = corpo

    def json(self):
        return _ler_json(self.corpo)

    def __repr__(self):
        return _t("Resposta({0}, {1})", self.status, _mostrar(self.corpo))


def resposta(status, valor=None):
    """Resposta com o status que você escolher: nuvem.resposta(404, {"erro": "não achei"})."""
    if isinstance(status, bool) or not isinstance(status, int) or not 200 <= status <= 599:
        raise _erro(_t("O status da resposta é um número de 200 a 599, mas veio {0}.", _mostrar(status)),
                    _t('Exemplo: nuvem.resposta(404, {"erro": "não achei"})'))
    valor = fuji_to_py(valor)
    if valor is None:
        return Resposta(status, _t("texto"), "")
    if isinstance(valor, str):
        return Resposta(status, _t("texto"), valor)
    return Resposta(status, "json", _para_json(valor))


def html(texto):
    """Resposta que o navegador mostra como página."""
    if not isinstance(texto, str):
        raise _erro(_t("html() recebe o texto da página, mas veio {0}.", _mostrar(texto)))
    return Resposta(200, "html", texto)


def _falha(status, motivo):
    return Resposta(status, "json", _json.dumps({_t("erro"): motivo}, ensure_ascii=False))


def _virar_resposta(valor):
    if isinstance(valor, Resposta):
        return valor
    if isinstance(valor, FujiErr):
        motivo = fuji_to_py(valor.value)
        return _falha(400, motivo if isinstance(motivo, str) else _mostrar(valor.value))
    if isinstance(valor, FujiOk):
        valor = valor.value
    if fuji_to_py(valor) is None:
        return Resposta(204, _t("texto"), "")
    return resposta(200, valor)


# ── Servidor ────────────────────────────────────────────────────────────────

def _partes(caminho):
    return [p for p in caminho.split("/") if p]


class Servidor:
    def __init__(self, nome):
        self.nome = nome
        self.porta = None                # só depois de abrir
        self._rotas = []                 # (metodo, partes, funcao)
        self._tarefas = []               # (segundos, funcao)
        self._parar = _threading.Event()
        self._chave = None
        self._vez = _threading.Lock()    # uma rota por vez
        self._http = None

    # ── montar ──────────────────────────────────────────────────────────────

    def rota(self, metodo, caminho, funcao):
        """rota("POST", "/tarefas/:id", funcao): a função recebe o pedido."""
        if not isinstance(metodo, str) or metodo.upper() not in METODOS:
            raise _erro(_t("Método desconhecido: {0}.", _mostrar(metodo)), _t("Os que existem: {0}",
                                                                        ', '.join(METODOS)))
        if not isinstance(caminho, str) or not caminho.startswith("/") or "?" in caminho:
            raise _erro(_t("O caminho começa com / e não leva ?, mas veio {0}.", _mostrar(caminho)),
                        _t('Exemplo: app.rota("GET", "/sensores/:id", ler)'))
        if not callable(funcao):
            raise _erro(_t("A rota precisa de uma função, mas veio {0} ({1}).",
                           _mostrar(funcao), nome_do_tipo(funcao)),
                        _t('Passe só o nome dela, sem parênteses: app.rota("GET", "/", inicio)'))
        if isinstance(funcao, FujiFunction):
            obrigatorios = [p for p in funcao.decl.params if not p.default]
            if not funcao.decl.params or len(obrigatorios) > 1:
                raise _erro(_t("A função da rota {0} precisa receber só o pedido.", caminho),
                            _t("Exemplo: fn {0}(pedido) { ... }", funcao.decl.name or _t("inicio")))
        partes = _partes(caminho)
        nomes = [p[1:] for p in partes if p.startswith(":")]
        if "" in nomes or len(set(nomes)) != len(nomes):
            raise _erro(_t("Os parâmetros de {0} precisam de nome, um diferente do outro.",
                           _mostrar(caminho)),
                        _t("Exemplo: /robos/:robo/sensores/:sensor"))
        metodo = metodo.upper()
        forma = [":" if p.startswith(":") else p for p in partes]
        for m, outras, _ in self._rotas:
            if m == metodo and [":" if p.startswith(":") else p for p in outras] == forma:
                raise _erro(_t("A rota {0} {1} já existe.", metodo, caminho))
        self._rotas.append((metodo, partes, funcao))
        return self

    def exigir_chave(self, variavel):
        """Só atende quem mandar a chave guardada nessa variável de ambiente (menos em /saude)."""
        valor = segredo(variavel)
        if isinstance(valor, FujiErr):
            raise _erro(str(valor.value), _t("Sem a chave, o serviço não abre. Defina a variável "
                                             "antes de rodar."),
                        _t("Nunca escreva a chave dentro do programa."))
        if len(valor.value) < MIN_CHAVE:
            raise _erro(_t("A chave em {0} é curta demais: use {1} caracteres ou mais.",
                           variavel, MIN_CHAVE),
                        _t("Dica: fuji.criptografia tem gerar_chave()."))
        self._chave = valor.value.encode("utf-8")
        return self

    def a_cada(self, tempo, funcao):
        """a_cada(5 s, trabalhar): roda a função sozinha enquanto o serviço está aberto."""
        segundos = tempo.valor_em("s") if type(tempo).__name__ == "Medida" else None
        if segundos is None or segundos <= 0:
            raise _erro(_t("a_cada() recebe um tempo maior que zero, mas veio {0}.", _mostrar(tempo)),
                        _t("Exemplo: app.a_cada(5 s, trabalhar)"))
        if not callable(funcao) or (isinstance(funcao, FujiFunction)
                                    and any(not p.default for p in funcao.decl.params)):
            raise _erro(_t("a_cada() precisa de uma função que não recebe nada."), _t("Exemplo: app.a_cada(5 s, trabalhar)"))
        if self._http is not None:
            raise _erro(_t("Use a_cada() antes de abrir o serviço."))
        self._tarefas.append((segundos, funcao))
        return self

    def _repetir(self, segundos, funcao, parar):
        while not parar.wait(segundos):
            try:
                with self._vez:                   # nunca junto com uma rota
                    funcao()
            except Exception as e:
                print(_t("[{0}] erro na tarefa que se repete: {1}", self.nome, e), file=_sys.stderr, flush=True)

    # ── responder ───────────────────────────────────────────────────────────

    def _achar(self, metodo, caminho):
        """(função, parâmetros, métodos que o caminho aceita). Rota fixa ganha de :parametro."""
        partes = [_uparse.unquote(p) for p in _partes(caminho)]
        melhor, aceitos = None, set()
        for m, molde, funcao in self._rotas:
            if len(molde) != len(partes):
                continue
            if any(not a.startswith(":") and a != b for a, b in zip(molde, partes)):
                continue
            aceitos.add(m)
            if m != metodo:
                continue
            peso = [p.startswith(":") for p in molde]     # False (fixa) vem antes
            if melhor is None or peso < melhor[0]:
                melhor = (peso, funcao, {a[1:]: b for a, b in zip(molde, partes) if a.startswith(":")})
        return (melhor[1], melhor[2], aceitos) if melhor else (None, {}, aceitos)

    def _autorizado(self, cabecalhos):
        if self._chave is None:
            return True
        tipo, _, chave = cabecalhos.get("authorization", "").partition(" ")
        return tipo.lower() == "bearer" and _hmac.compare_digest(chave.strip().encode("utf-8"), self._chave)

    def _atender(self, metodo, alvo, cabecalhos, corpo):
        caminho, _, consulta = alvo.partition("?")
        funcao, parametros, aceitos = self._achar(metodo, caminho)
        if caminho in ("/saude", "/health") and not aceitos and metodo == "GET":
            return Resposta(200, "json", '{"ok": true}')
        if not self._autorizado(cabecalhos):
            return _falha(401, _t("falta a chave ou ela não confere"))
        if funcao is None:
            return _falha(405, _t("este caminho não aceita esse método")) if aceitos else _falha(404, _t("caminho não encontrado"))
        pedido = Pedido(metodo, _uparse.unquote(caminho), parametros,
                        dict(_uparse.parse_qsl(consulta, keep_blank_values=True)), cabecalhos, corpo)
        try:
            with self._vez:
                if isinstance(funcao, FujiFunction) and funcao._interp is not None:
                    valor = funcao._interp._call_fuji_fn(funcao, [pedido])
                else:
                    valor = funcao(pedido)
            return _virar_resposta(valor)
        except Exception as e:
            print(_t("[{0}] erro em {1} {2}: {3}", self.nome, metodo, caminho, e), file=_sys.stderr, flush=True)
            return _falha(500, _t("erro interno"))

    def simular(self, metodo, caminho, valor=None, chave=None):
        """Um pedido de mentira, sem rede: devolve a Resposta. É assim que se testa um serviço."""
        if not isinstance(metodo, str) or metodo.upper() not in METODOS:
            raise _erro(_t("Método desconhecido: {0}.", _mostrar(metodo)), _t("Os que existem: {0}",
                                                                        ', '.join(METODOS)))
        if not isinstance(caminho, str) or not caminho.startswith("/"):
            raise _erro(_t("O caminho começa com /, mas veio {0}.", _mostrar(caminho)))
        cru = fuji_to_py(valor)
        corpo = "" if cru is None else cru if isinstance(cru, str) else _para_json(valor)
        cru_chave = fuji_to_py(chave)
        cabecalhos = {} if cru_chave is None else {"authorization": f"Bearer {cru_chave}"}
        return self._atender(metodo.upper(), caminho, cabecalhos, corpo)

    # ── rede ────────────────────────────────────────────────────────────────

    def _ligar(self, porta):
        na_nuvem = _os.environ.get("PORT", "").strip()
        porta = fuji_to_py(porta)
        if porta is None:
            porta = na_nuvem or PORTA_PADRAO
            if isinstance(porta, str):
                if not porta.isdigit():
                    raise _erro(_t("A variável PORT precisa ser um número, mas veio {0}.", _mostrar(porta)))
                porta = int(porta)
        if isinstance(porta, bool) or not isinstance(porta, int) or not 0 <= porta <= 65535:
            raise _erro(_t("A porta é um número de 0 a 65535, mas veio {0}.", _mostrar(porta)), _t("Exemplo: app.abrir(8080)"))
        endereco = "0.0.0.0" if na_nuvem else "127.0.0.1"
        if self._http is not None:
            raise _erro(_t("O serviço {0} já está aberto na porta {1}.", self.nome, self.porta))
        try:
            self._http = _fazer_http(self, endereco, porta)
        except OSError as e:
            raise _erro(_t("Não consegui abrir a porta {0}: outro programa está usando, ou ela é "
                           "reservada.", porta),
                        _t("Escolha outra: app.abrir(8081)"), _t("Detalhe técnico: {0}", e)) from None
        self.porta = self._http.server_address[1]
        self._parar = _threading.Event()
        for segundos, funcao in self._tarefas:
            _threading.Thread(target=self._repetir, args=(segundos, funcao, self._parar), daemon=True).start()

    def abrir(self, porta=None):
        """Atende até o Ctrl+C (ou até a nuvem mandar parar). Sem porta: PORT, ou 8080."""
        self._ligar(porta)
        antes = None
        if _threading.current_thread() is _threading.main_thread():
            # A nuvem avisa com SIGTERM: acaba o que está fazendo e sai.
            antes = _signal.signal(_signal.SIGTERM, lambda *_: _threading.Thread(target=self._http.shutdown).start())
        print(_t("{0}: atendendo em http://localhost:{1}  (Ctrl+C para parar)", self.nome, self.porta), flush=True)
        try:
            self._http.serve_forever(poll_interval=0.2)
        except KeyboardInterrupt:
            pass
        finally:
            if antes is not None:
                _signal.signal(_signal.SIGTERM, antes)
            self._desligar()
        print(_t("{0}: parou.", self.nome), flush=True)

    def abrir_ao_lado(self, porta=0):
        """Atende sem prender o programa (a porta 0 escolhe uma livre). Devolve o endereço."""
        self._ligar(porta)
        _threading.Thread(target=self._http.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()
        return f"http://127.0.0.1:{self.porta}"

    def _desligar(self):
        http, self._http, self.porta = self._http, None, None
        self._parar.set()
        with self._vez:                           # espera a tarefa que estiver no meio
            pass
        if http is not None:
            http.server_close()

    def fechar(self):
        """Para o serviço aberto com abrir_ao_lado."""
        if self._http is not None:
            self._http.shutdown()
            self._desligar()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.fechar()
        return False

    def __repr__(self):
        return _t('Servidor("{0}", {1} rota(s), {2})',
                  self.nome, len(self._rotas), _t("aberto") if self._http else _t("fechado"))


def servidor(nome):
    """Um serviço novo, sem rota nenhuma (só /saude, que responde {"ok": true})."""
    if not isinstance(nome, str) or not nome.strip():
        raise _erro(_t("O serviço precisa de um nome em texto, mas veio {0}.", _mostrar(nome)),
                    _t('Exemplo: let app = nuvem.servidor("estufa")'))
    return Servidor(nome.strip())


def _fazer_http(app, endereco, porta):
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    vagas = _threading.BoundedSemaphore(MAX_CONEXOES)

    class Conexao(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        timeout = ESPERA_CONEXAO

        def version_string(self):
            return "Fuji"

        def log_message(self, *_):
            pass                                  # o log é o de _registrar

        def _registrar(self, status, inicio):
            print(_json.dumps(_chaves({
                "hora": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"),
                "servico": app.nome, "metodo": self.command, "caminho": self.path.partition("?")[0],
                "status": status, "ms": round((_time.perf_counter() - inicio) * 1000)}), ensure_ascii=False), flush=True)

        def _mandar(self, r, inicio, fechar=False):
            dados = r.corpo.encode("utf-8", errors="replace")
            self.send_response(r.status)
            if r.status not in (204, 304):
                self.send_header("Content-Type", Resposta._TIPOS[r.tipo])
                self.send_header("Content-Length", str(len(dados)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cache-Control", "no-store")
            if r.status == 401:
                self.send_header("WWW-Authenticate", "Bearer")
            if fechar:
                self.send_header("Connection", "close")
                self.close_connection = True
            self.end_headers()
            if self.command != "HEAD" and r.status not in (204, 304):
                self.wfile.write(dados)
            self._registrar(r.status, inicio)

        def _tratar(self):
            inicio = _time.perf_counter()
            tamanho = self.headers.get("Content-Length", "0").strip()
            # Recusas antes de ler o corpo: fecham a conexão, porque sobrou corpo nela.
            if self.headers.get("Transfer-Encoding"):
                return self._mandar(_falha(411, _t("mande o tamanho do corpo (Content-Length)")), inicio, True)
            if not (tamanho.isascii() and tamanho.isdigit()):
                return self._mandar(_falha(400, _t("Content-Length inválido")), inicio, True)
            if len(tamanho) > 12 or int(tamanho) > MAX_CORPO:
                return self._mandar(_falha(413, _t("corpo grande demais")), inicio, True)
            dados = self.rfile.read(int(tamanho))
            if len(dados) != int(tamanho):
                self.close_connection = True
                return None
            try:
                corpo = dados.decode("utf-8")
            except UnicodeDecodeError:
                return self._mandar(_falha(400, _t("o corpo não é texto UTF-8")), inicio)
            metodo = "GET" if self.command == "HEAD" else self.command
            cabecalhos = {k.lower(): v for k, v in self.headers.items()}
            return self._mandar(app._atender(metodo, self.path, cabecalhos, corpo), inicio)

        do_GET = do_HEAD = do_POST = do_PUT = do_PATCH = do_DELETE = _tratar

    class Http(ThreadingHTTPServer):
        daemon_threads = False         # ao parar, espera acabar o que está atendendo
        block_on_close = True
        request_queue_size = FILA
        # No Windows, SO_REUSEADDR deixaria dois programas na mesma porta.
        allow_reuse_address = _sys.platform != "win32"

        def process_request(self, request, client_address):
            if not vagas.acquire(blocking=False):
                try:
                    request.sendall(b"HTTP/1.1 503 Service Unavailable\r\nContent-Length: 0\r\nConnection: close\r\n\r\n")
                except OSError:
                    pass
                self.shutdown_request(request)
                return
            try:
                super().process_request(request, client_address)
            except BaseException:
                vagas.release()
                raise

        def process_request_thread(self, request, client_address):
            try:
                super().process_request_thread(request, client_address)
            finally:
                vagas.release()

        def handle_error(self, request, client_address):
            e = _sys.exc_info()[1]
            if not isinstance(e, (ConnectionError, TimeoutError)):     # cliente que desistiu não é erro
                print(_t("[{0}] erro na conexão: {1}: {2}", app.nome, type(e).__name__, e), file=_sys.stderr, flush=True)

    return Http((endereco, porta), Conexao)


# ── O outro lado: falar com um serviço ──────────────────────────────────────

class _SemDesvio(_urequest.HTTPRedirectHandler):
    """Não segue desvio: a chave não pode ir parar em outro endereço."""

    def redirect_request(self, *_):
        return None


_abridor = _urequest.build_opener(_SemDesvio)


def _falar(metodo, url, corpo, chave):
    onde = _t("nuvem.enviar") if corpo is not None else _t("nuvem.buscar")
    if not isinstance(url, str):
        raise _erro(_t("O endereço é um texto, mas veio {0}.", _mostrar(url)))
    partes = _uparse.urlsplit(url)
    if partes.scheme not in ("http", "https") or not partes.hostname:
        return FujiErr(_t("{0}: o endereço precisa começar com https:// (ou http:// neste "
                          "computador)", onde))
    cabecalhos = {"Accept": "application/json", "User-Agent": "Fuji"}
    chave = fuji_to_py(chave)
    if chave is not None:
        if not isinstance(chave, str) or "\n" in chave or "\r" in chave:
            raise _erro(_t("A chave é um texto de uma linha só."))
        if partes.scheme == "http" and partes.hostname not in _LOCAIS:
            return FujiErr(_t("{0}: não mando a chave por http://, qualquer um na rede leria. Use "
                              "https://", onde))
        cabecalhos["Authorization"] = f"Bearer {chave}"
    dados = None
    if corpo is not None:
        dados = corpo.encode("utf-8")
        cabecalhos["Content-Type"] = "application/json; charset=utf-8"
    try:
        req = _urequest.Request(url, data=dados, method=metodo, headers=cabecalhos)
        with _abridor.open(req, timeout=ESPERA_CLIENTE) as r:
            bruto = r.read(MAX_RESPOSTA + 1)
            tipo = r.headers.get("Content-Type", "")
    except _uerror.HTTPError as e:
        motivo = ""
        try:
            lido = _json.loads(e.read(MAX_CORPO).decode("utf-8"))
            motivo = lido.get("error") or lido.get("erro", "") if isinstance(lido, dict) else ""
        except (ValueError, OSError):
            pass
        return FujiErr(_t("{0}: o serviço respondeu {1}", onde, e.code) + (f": {motivo}" if motivo else ""))
    except (OSError, ValueError) as e:
        motivo = getattr(e, "reason", None) or e
        return FujiErr(_t("{0}: não consegui falar com {1} ({2})", onde, partes.hostname, motivo))
    if len(bruto) > MAX_RESPOSTA:
        return FujiErr(_t("{0}: resposta grande demais", onde))
    texto = bruto.decode("utf-8", errors="replace")
    if "json" not in tipo:
        return FujiOk(texto)
    valor = _ler_json(texto)
    return valor if isinstance(valor, FujiOk) else FujiErr(_t("{0}: a resposta não é um JSON válido", onde))


def buscar(url, chave=None):
    """GET num serviço: Ok(valor) ou Err(motivo)."""
    return _falar("GET", url, None, chave)


def enviar(url, valor, chave=None):
    """POST com o valor em JSON: Ok(resposta) ou Err(motivo)."""
    return _falar("POST", url, _para_json(valor), chave)


def segredo(variavel):
    """Lê um segredo de uma variável de ambiente: Ok(texto) ou Err(motivo)."""
    if not isinstance(variavel, str) or not variavel.strip():
        raise _erro(_t("segredo() recebe o nome da variável, mas veio {0}.", _mostrar(variavel)),
                    _t('Exemplo: nuvem.segredo("CHAVE_DA_ESTUFA")'))
    valor = _os.environ.get(variavel, "").strip()
    return FujiOk(valor) if valor else FujiErr(_t("a variável de ambiente {0} não está definida", variavel))


MODULE = {
    "servidor": servidor,
    "resposta": resposta,
    "html":     html,
    "buscar":   buscar,
    "enviar":   enviar,
    "segredo":  segredo,
}

_apelidar(globals())          # os nomes em inglês (fuji/idiomas/nomes.py)
