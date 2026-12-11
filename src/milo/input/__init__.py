"""Input handling — key reading and escape sequence parsing."""

from milo.input._platform import is_tty
from milo.input._reader import KeyReader
from milo.types import Key, SpecialKey

__all__ = ["Key", "KeyReader", "SpecialKey", "is_tty"]
