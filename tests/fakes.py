"""Fake backend: plays back scripted events, no SDK process, no key, no network."""

from __future__ import annotations

from collections.abc import AsyncIterator, Sequence

from saca.agent import Event


class FakeBackend:
    def __init__(self, turns: Sequence[Sequence[Event | Exception]]) -> None:
        self._turns = list(turns)
        self.prompts: list[str] = []
        self.interrupted = 0
        self.closed = False
        self.model: str | None = None

    async def send(self, prompt: str) -> AsyncIterator[Event]:
        self.prompts.append(prompt)
        for item in self._turns.pop(0):
            if isinstance(item, Exception):
                raise item
            yield item

    async def interrupt(self) -> None:
        self.interrupted += 1

    async def set_model(self, model: str) -> None:
        self.model = model

    async def close(self) -> None:
        self.closed = True

    def set_budget(self, remaining_usd):
        self.budget = remaining_usd

    async def restart(self, *, resume=None):
        self.restarted = [*getattr(self, "restarted", []), resume]
