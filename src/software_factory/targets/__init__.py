"""The target profiles, one package each, and the one this factory runs with."""

from importlib import import_module

from software_factory import config
from software_factory.target import Target


def load(name: str) -> Target:
    try:
        module = import_module(f"{__name__}.{name}")
    except ModuleNotFoundError as e:
        if e.name != f"{__name__}.{name}":
            raise
        raise RuntimeError(f"SF_TARGET={name}: no profile software_factory/targets/{name}") from e
    return module.TARGET


TARGET = load(config.TARGET_NAME)
