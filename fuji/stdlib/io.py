"""
fuji/stdlib/io.py — Operacoes de entrada/saida (arquivos CSV, texto)
Retorna Result<T, str> (Ok/Err) para operacoes com arquivos.
"""
import os, csv, io as _py_io
from ..idiomas import t as _t
from fuji.bridges.python_bridge import py_to_fuji
from fuji.interpreter import FujiOk, FujiErr


def _ok(value):
    return FujiOk(py_to_fuji(value))      # .valor não converte: None vira null aqui


def _err(msg):
    return FujiErr(str(msg))


def _falha(operacao, caminho, e):
    """Traduz o erro do sistema de arquivos pra português, com o caminho."""
    if isinstance(e, FileNotFoundError):
        motivo = _t("arquivo não encontrado: {0}", caminho)
    elif isinstance(e, IsADirectoryError):
        motivo = _t("{0} é uma pasta, não um arquivo", caminho)
    elif isinstance(e, PermissionError):
        motivo = _t("sem permissão pra acessar {0}", caminho)
    elif isinstance(e, UnicodeDecodeError):
        motivo = _t("{0} não é um arquivo de texto UTF-8", caminho)
    elif isinstance(e, NotADirectoryError):
        motivo = _t("uma parte do caminho {0} não é pasta", caminho)
    elif isinstance(e, OSError):
        motivo = _t("o sistema não deixou usar {0} ({1})", caminho, e.strerror or _t("erro do sistema"))
    else:
        motivo = _t("não deu pra ler/escrever {0}", caminho)
    return _err(f"{operacao}: {motivo}")


def read_text(path: str) -> object:
    """Le um arquivo texto e retorna Ok(conteudo) ou Err(erro)."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return _ok(f.read())
    except Exception as e:
        return _falha("read_text", path, e)


def write_text(path: str, content: str) -> object:
    """Escreve conteudo em um arquivo texto. Retorna Ok(null) ou Err(erro)."""
    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        return _ok(None)
    except Exception as e:
        return _falha("write_text", path, e)


def read_lines(path: str) -> object:
    """Le linhas de um arquivo texto. Retorna Ok(lista) ou Err(erro)."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return _ok([line.rstrip("\n\r") for line in f])
    except Exception as e:
        return _falha("read_lines", path, e)


def read_csv(path: str, **kwargs) -> object:
    """Le um CSV e retorna Ok(lista de dicts) ou Err(erro).
    
    Suporta kwargs do Python csv.DictReader (delimiter, quotechar, etc).
    """
    try:
        rows = []
        with open(path, "r", newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f, **kwargs)
            for row in reader:
                rows.append(dict(row))
        return _ok(rows)
    except Exception as e:
        return _falha("read_csv", path, e)


def write_csv(path: str, rows: list, fieldnames: list | None = None) -> object:
    """Escreve uma lista de dicts em CSV. Retorna Ok(null) ou Err(erro).
    
    Se fieldnames for None, usa as chaves do primeiro dict.
    """
    try:
        if not rows:
            return _err(_t("write_csv: lista vazia"))
        if fieldnames is None:
            fieldnames = list(rows[0].keys())
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
        return _ok(None)
    except Exception as e:
        return _falha("write_csv", path, e)


def read_csv_pandas(path: str, **kwargs) -> object:
    """Le CSV com pandas e retorna Ok(DataFrame) ou Err(erro).
    
    Requer pandas instalado. Suporta kwargs do pd.read_csv.
    """
    try:
        import pandas as pd
        df = pd.read_csv(path, **kwargs)
        return _ok(df)
    except ImportError:
        return _err(_t("read_csv_pandas: pandas nao instalado (pip install pandas)"))
    except Exception as e:
        return _falha("read_csv_pandas", path, e)


def write_csv_pandas(path: str, df, **kwargs) -> object:
    """Escreve DataFrame pandas em CSV. Retorna Ok(null) ou Err(erro).
    
    Suporta kwargs do df.to_csv (index, sep, etc).
    """
    try:
        df.to_csv(path, **kwargs)
        return _ok(None)
    except Exception as e:
        return _falha("write_csv_pandas", path, e)


def file_exists(path: str) -> object:
    """Verifica se um arquivo existe. Retorna Ok(true/false)."""
    return _ok(os.path.isfile(path))


def remove(path: str) -> object:
    """Remove um arquivo. Retorna Ok(null) ou Err(erro)."""
    try:
        os.remove(path)
        return _ok(None)
    except Exception as e:
        return _falha("remove", path, e)


MODULE = {
    "read_text": read_text,
    "write_text": write_text,
    "read_lines": read_lines,
    "read_csv": read_csv,
    "write_csv": write_csv,
    "read_csv_pandas": read_csv_pandas,
    "write_csv_pandas": write_csv_pandas,
    "file_exists": file_exists,
    "remove": remove,
}
