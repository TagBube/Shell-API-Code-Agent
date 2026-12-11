"""Slash commands: /help /model /clear /cost /status /budget /exit (compact/resume: milestone 5)."""

from . import builtin  # noqa: F401  (registers the commands)
from .registry import REGISTRY, CommandContext, dispatch

__all__ = ["REGISTRY", "CommandContext", "dispatch"]
