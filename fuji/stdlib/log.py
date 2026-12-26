"""
fuji/stdlib/log.py: logging, on top of Python's logging
Structured log with levels: debug, info, warn, error.
"""
import logging as _logging
from fuji.interpreter import FujiOk, FujiErr, NULL

_logging.basicConfig(
    level=_logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)


def _logger():
    return _logging.getLogger("fuji")


def info(msg: str) -> object:
    _logger().info(msg)
    return FujiOk(NULL)


def warn(msg: str) -> object:
    _logger().warning(msg)
    return FujiOk(NULL)


def error(msg: str) -> object:
    _logger().error(msg)
    return FujiOk(NULL)


def debug(msg: str) -> object:
    _logger().debug(msg)
    return FujiOk(NULL)


def set_level(level: str) -> object:
    levels = {
        "debug": _logging.DEBUG,
        "info": _logging.INFO,
        "warn": _logging.WARNING,
        "error": _logging.ERROR,
    }
    lvl = levels.get(level)
    if lvl is None:
        return FujiErr(
            "invalid log level: '{0}'. Use: debug, info, warn, error".format(level)
        )
    _logger().setLevel(lvl)
    return FujiOk(NULL)


def disable() -> object:
    _logger().disabled = True
    return FujiOk(NULL)


def enable() -> object:
    _logger().disabled = False
    return FujiOk(NULL)


MODULE = {
    "info":      info,
    "warn":      warn,
    "error":     error,
    "debug":     debug,
    "set_level": set_level,
    "disable":   disable,
    "enable":    enable,
}
