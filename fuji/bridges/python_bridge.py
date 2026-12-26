"""
fuji/bridges/python_bridge.py — Bridge genérica Python ↔ Fuji.

Responsabilidades:
  1. Importar qualquer módulo Python pelo nome.
  2. Converter tipos bidirecionalmente (None ↔ NULL, tuple ↔ list, etc.).
  3. Acessar/chamar membros de objetos Python com conversão automática.

Uso no interpretador:
    from fuji.bridges.python_bridge import (
        import_py_module, build_py_module_tree,
        py_getattr, py_setattr, py_call,
        py_to_fuji, fuji_to_py,
    )
"""

import importlib
import sys
from ..idiomas import t as _t


# ── Lazy imports (evita circular: interpreter → bridge → interpreter) ───────

_MOD = None                 # fuji.interpreter, guardado no primeiro uso

def _interp(attr: str):
    global _MOD
    if _MOD is None:
        import fuji.interpreter as _i
        _MOD = _i
    return getattr(_MOD, attr)


# ── Importação genérica de módulos ──────────────────────────────────────────

def import_py_module(name: str):
    """Importa qualquer módulo Python pelo nome totalmente qualificado.

    Args:
        name: "os.path", "numpy", "sklearn.linear_model", etc.

    Returns:
        O módulo Python importado (objeto module real).

    Raises:
        RuntimeError: módulo não encontrado ou erro de import.
    """
    try:
        return importlib.import_module(name)
    except ImportError as e:
        raise RuntimeError(_erro_import(name, e)) from e


def _erro_import(name: str, e: ImportError) -> str:
    """Mensagem em português para `import py.x` que não deu certo."""
    falta = getattr(e, "name", None) or name
    linhas = [_t("Módulo Python '{0}' não encontrado.", name)]
    if not isinstance(e, ModuleNotFoundError):
        linhas = [_t("Módulo Python '{0}' existe, mas não carregou: {1}", name, e)]
    elif falta.split(".")[0] != name.split(".")[0]:
        linhas.append(_t("Ele precisa do módulo '{0}', que não está instalado.", falta))
    if getattr(sys, "frozen", False):
        # Executável (PyInstaller): só vem a biblioteca padrão do Python e não há pip.
        linhas.append(_t("A Fuji instalada sem Python traz só a biblioteca padrão do Python."))
        linhas.append(_t("Dica: para usar bibliotecas como numpy ou pandas, instale a Fuji"))
        linhas.append(_t("com Python (README, seção Instalação) e rode de lá."))
    else:
        linhas.append(_t("Dica: instale com 'pip install {0}'.", falta.split('.')[0]))
    corpo = "".join(f"║  {l}\n" for l in linhas)
    return (_t("\n"
               "╔══ ERRO FUJI — Bridge Python ════════════════\n"
               "{0}╚═══════════════════════════════════════════════", corpo))


def build_py_module_tree(path: list[str]):
    """Importa módulo Python e constrói árvore de FujiModule.

    Para path = ["py", "os", "path"]:
        importa "os.path"
        retorna FujiModule("py", {"os": FujiModule("os", {"path": FujiModule("path", py_module=<module os.path>)})})

    Para path = ["os"] (import direto):
        importa "os"
        retorna FujiModule("os", py_module=<module os>)

    Para path = ["py", "numpy"]:
        importa "numpy"
        retorna FujiModule("py", {"numpy": FujiModule("numpy", py_module=<module numpy>)})
    """
    mod_name = ".".join(path[1:] if path[0] == "py" else path)
    py_mod = import_py_module(mod_name)
    FujiModule = _interp("FujiModule")
    path_len = len(path)
    current = FujiModule(path[-1], py_module=py_mod)
    for i in range(path_len - 2, -1, -1):
        current = FujiModule(path[i], {path[i + 1]: current})
    return current


# ── Acesso a membros de objetos Python ───────────────────────────────────────

def py_getattr(obj, name: str):
    """Acessa atributo de objeto Python com conversão de tipos.

    O resultado passa por py_to_fuji() para conversão automática:
    None → NULL, tuple → list, etc.
    """
    val = getattr(obj, name)
    return py_to_fuji(val)


def py_setattr(obj, name: str, value):
    """Define atributo em objeto Python com conversão de tipos."""
    setattr(obj, name, fuji_to_py(value))


def py_call(obj, *args, **kwargs):
    """Chama callable Python com conversão bidirecional de tipos.

    1. Converte argumentos Fuji → Python (fuji_to_py)
    2. Chama o callable
    3. Converte resultado Python → Fuji (py_to_fuji)
    """
    py_args = tuple(fuji_to_py(a) for a in args)
    py_kwargs = {k: fuji_to_py(v) for k, v in kwargs.items()}
    result = obj(*py_args, **py_kwargs)
    return py_to_fuji(result)


def py_call_method(obj, method_name: str, *args):
    """Acessa método e chama em um passo."""
    method = getattr(obj, method_name)
    return py_call(method, *args)


# ── Conversão bidirecional de tipos ─────────────────────────────────────────

def py_to_fuji(value):
    """Converte valor Python para representação Fuji.

    Regras de conversão:
        None                        → NULL (FujiNull)
        list                        → list (recursivo)
        dict (exato, não subclasse) → dict (recursivo)
        int | float | str | bool    → mantém (mesmo tipo)
        tuple                       → mantém (tupla é útil para
                                      indexação numpy/pandas via tup())
        qualquer outro              → mantém como referência opaca

    Referências opacas preservam a identidade do objeto Python e
    permitem chamar métodos e acessar atributos através da bridge.
    Tuplas NÃO são convertidas para list para que ``tup(a,b)`` continue
    funcionando como índice para numpy/pandas (ex: mat[0,1]).
    Subclasses de dict (ex: sklearn Bunch) não são convertidas
    porque elas suportam acesso por atributo (bunch.data).
    """
    if value is None:
        return _interp("NULL")
    if isinstance(value, (int, float, str, bool)):
        return value
    if isinstance(value, list):
        return [py_to_fuji(v) for v in value]
    if isinstance(value, (type({}.keys()), type({}.values()), type({}.items()))):
        return [py_to_fuji(v) for v in value]      # d.keys() é lista na Fuji
    if type(value) is dict:
        return {py_to_fuji(k): py_to_fuji(v) for k, v in value.items()}
    # Mantém referências opacas (arrays, DataFrames, módulos, tuplas,
    # subclasses de dict como sklearn Bunch, …)
    return value


_SIMPLES = frozenset((int, float, str, bool))   # passam direto, sem conversão

def fuji_to_py(value):
    """Converte valor Fuji para representação Python.

    Regras de conversão:
        FujiNull    → None
        list        → list (recursivo)
        dict        → dict (recursivo)
        int|float|str|bool → mantém
        qualquer outro     → mantém (referência opaca)
    """
    if type(value) in _SIMPLES:
        return value
    FN = _interp("FujiNull")
    if isinstance(value, FN):
        return None
    if isinstance(value, (int, float, str, bool)):
        return value
    if isinstance(value, list):
        return [fuji_to_py(v) for v in value]
    if isinstance(value, dict):
        return {fuji_to_py(k): fuji_to_py(v) for k, v in value.items()}
    # Referência opaca — passa direto
    return value
