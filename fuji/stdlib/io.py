"""
fuji/stdlib/io.py: files (text and CSV)
Returns Ok or Err for every file operation.
"""
import os, csv, io as _py_io
from fuji.bridges.python_bridge import py_to_fuji
from fuji.interpreter import FujiOk, FujiErr


def _ok(value):
    return FujiOk(py_to_fuji(value))      # .value does not convert: None becomes null here


def _err(msg):
    return FujiErr(str(msg))


def _failure(operation, path, e):
    """Turns the file system error into a clear sentence, with the path."""
    if isinstance(e, FileNotFoundError):
        reason = "file not found: {0}".format(path)
    elif isinstance(e, IsADirectoryError):
        reason = "{0} is a folder, not a file".format(path)
    elif isinstance(e, PermissionError):
        reason = "no permission to access {0}".format(path)
    elif isinstance(e, UnicodeDecodeError):
        reason = "{0} is not a UTF-8 text file".format(path)
    elif isinstance(e, NotADirectoryError):
        reason = "a part of the path {0} is not a folder".format(path)
    elif isinstance(e, OSError):
        reason = "the system did not allow using {0} ({1})".format(path, e.strerror or "system error")
    else:
        reason = "could not read/write {0}".format(path)
    return _err(f"{operation}: {reason}")


def read_text(path: str) -> object:
    """Reads a text file and returns Ok(content) or Err(error)."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return _ok(f.read())
    except Exception as e:
        return _failure("read_text", path, e)


def write_text(path: str, content: str) -> object:
    """Writes content to a text file. Returns Ok(null) or Err(error)."""
    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        return _ok(None)
    except Exception as e:
        return _failure("write_text", path, e)


def read_lines(path: str) -> object:
    """Reads the lines of a text file. Returns Ok(list) or Err(error)."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return _ok([line.rstrip("\n\r") for line in f])
    except Exception as e:
        return _failure("read_lines", path, e)


def read_csv(path: str, **kwargs) -> object:
    """Reads a CSV and returns Ok(list of dicts) or Err(error).
    Accepts the options of Python's csv.DictReader (delimiter, quotechar, etc).
    """
    try:
        rows = []
        with open(path, "r", newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f, **kwargs)
            for row in reader:
                rows.append(dict(row))
        return _ok(rows)
    except Exception as e:
        return _failure("read_csv", path, e)


def write_csv(path: str, rows: list, fieldnames: list | None = None) -> object:
    """Writes a list of dicts as CSV. Returns Ok(null) or Err(error).
    If fieldnames is None, uses the keys of the first dict.
    """
    try:
        if not rows:
            return _err("write_csv: empty list")
        if fieldnames is None:
            fieldnames = list(rows[0].keys())
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
        return _ok(None)
    except Exception as e:
        return _failure("write_csv", path, e)


def read_csv_pandas(path: str, **kwargs) -> object:
    """Reads a CSV with pandas and returns Ok(DataFrame) or Err(error).
    Needs pandas installed. Accepts the options of pd.read_csv.
    """
    try:
        import pandas as pd
        df = pd.read_csv(path, **kwargs)
        return _ok(df)
    except ImportError:
        return _err("read_csv_pandas: pandas is not installed (pip install pandas)")
    except Exception as e:
        return _failure("read_csv_pandas", path, e)


def write_csv_pandas(path: str, df, **kwargs) -> object:
    """Writes a pandas DataFrame as CSV. Returns Ok(null) or Err(error).
    Accepts the options of df.to_csv (index, sep, etc).
    """
    try:
        df.to_csv(path, **kwargs)
        return _ok(None)
    except Exception as e:
        return _failure("write_csv_pandas", path, e)


def file_exists(path: str) -> object:
    """Checks whether a file exists. Returns Ok(true/false)."""
    return _ok(os.path.isfile(path))


def remove(path: str) -> object:
    """Removes a file. Returns Ok(null) or Err(error)."""
    try:
        os.remove(path)
        return _ok(None)
    except Exception as e:
        return _failure("remove", path, e)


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
