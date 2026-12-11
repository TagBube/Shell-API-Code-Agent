"""Demo mode: scripted backend for trying the interface without an API key.

Uses the real UI, permission prompts, budget bar and commands; only the model is replaced by a
script. No network access, no API calls, nothing is changed on disk.
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import AsyncIterator
from typing import Any

from .agent import Event, Notice, SessionInfo, SessionStart, TextDelta, ToolCall, TurnEnd
from .auth import Credentials
from .costs import ModelUsageRow
from .permissions import pre_tool_use_hook

DEMO_CREDENTIALS = Credentials("sk-ant-demo-" + "x" * 30, "demo")
COST_PER_TURN = 0.45  # large on purpose, so the budget bar and warnings show up quickly

EDIT_INPUT = {
    "file_path": "src/app.py",
    "old_string": "def greet():\n    print('hallo')",
    "new_string": "def greet(name: str) -> None:\n    print(f'hallo {name}')",
}


def demo_sessions(folder) -> list[SessionInfo]:
    now = int(time.time() * 1000)
    return [
        SessionInfo("demo-3", "Funktion greet erweitern", now - 20 * 60_000),
        SessionInfo("demo-2", "Tests für costs.py schreiben", now - 5 * 3_600_000),
        SessionInfo("demo-1", "README überarbeiten", now - 3 * 86_400_000),
    ]


class DemoBackend:
    def __init__(self, permissions: Any, model: str, delay: float = 0.02) -> None:
        self._permissions = permissions
        self._model = model
        self._delay = delay
        self._interrupted = False
        self._cumulative = 0.0
        self._turns = 0

    # ---- Backend protocol
    def set_budget(self, remaining_usd: float | None) -> None:
        pass

    async def restart(self, *, resume: str | None = None) -> None:
        self._cumulative = 0.0

    async def interrupt(self) -> None:
        self._interrupted = True

    async def set_model(self, model: str) -> None:
        self._model = model

    async def close(self) -> None:
        pass

    # ---- helpers
    async def _say(self, text: str) -> AsyncIterator[Event]:
        for word in text.split(" "):
            if self._interrupted:
                return
            yield TextDelta(word + " ")
            await asyncio.sleep(self._delay)

    async def _allowed(self, name: str, tool_input: dict[str, Any]) -> bool:
        result = await self._permissions.can_use_tool(name, tool_input, None)
        return getattr(result, "behavior", "") == "allow"

    # ---- script
    async def send(self, prompt: str) -> AsyncIterator[Event]:
        self._interrupted = False
        self._turns += 1
        yield SessionStart("ANTHROPIC_API_KEY", self._model, "demo-session")
        lowered = prompt.lower()

        if lowered.startswith("/compact"):
            async for e in self._say("Ich fasse den bisherigen Verlauf zusammen."):
                yield e
            yield Notice("Kontext wurde verdichtet.")
            self._cumulative += 0.02
            yield TurnEnd(self._cumulative, False, "success", "demo-session")
            return

        if "frage" in lowered:
            async for e in self._say("Ich habe eine Rückfrage, bevor ich anfange."):
                yield e
            questions = [
                {
                    "header": "Ansatz",
                    "question": "Wie soll ich vorgehen?",
                    "multiSelect": False,
                    "options": [
                        {"label": "Klein anfangen", "description": "nur eine Funktion anpassen"},
                        {"label": "Komplett umbauen", "description": "mehr Aufwand, sauberer"},
                    ],
                }
            ]
            result = await self._permissions.can_use_tool(
                "AskUserQuestion", {"questions": questions}, None
            )
            answer = getattr(result, "updated_input", None) or {}
            picked = (answer.get("answers") or {}).get("Wie soll ich vorgehen?", "—")
            async for e in self._say(f"Verstanden: {picked}. So machen wir es."):
                yield e
        elif "außerhalb" in lowered or "ausserhalb" in lowered:
            async for e in self._say("Ich schaue kurz in eine Systemdatei."):
                yield e
            yield ToolCall("demo-Read", "Read", "/etc/hosts")
            allowed = await self._allowed("Read", {"file_path": "/etc/hosts"})
            msg = "Gelesen." if allowed else "Okay, das lasse ich aus."
            async for e in self._say(msg):
                yield e
        elif "push" in lowered:
            async for e in self._say("Ich versuche, die Änderungen zu pushen."):
                yield e
            yield ToolCall("demo-push", "Bash", "git push origin main")
            verdict = await pre_tool_use_hook(
                {"tool_name": "Bash", "tool_input": {"command": "git push origin main"}}, "t", None
            )
            reason = verdict["hookSpecificOutput"]["permissionDecisionReason"]
            async for e in self._say(f"Blockiert: {reason}"):
                yield e
        else:
            async for e in self._say(
                "Ich sehe mir zuerst die README an und passe dann die Funktion an."
            ):
                yield e
            yield ToolCall("demo-Read", "Read", "README.md")
            _ = await self._allowed("Read", {"file_path": "README.md"})
            async for e in self._say("\nDie Funktion `greet` braucht einen Namen."):
                yield e
            yield ToolCall("demo-Edit", "Edit", "src/app.py")
            allowed = await self._allowed("Edit", EDIT_INPUT)
            if allowed:
                yield ToolCall("demo-Bash", "Bash", "pytest -q")
                allowed = await self._allowed("Bash", {"command": "pytest -q"})
                text = (
                    "\nTests laufen durch. Fertig."
                    if allowed
                    else "\nIch habe die Tests nicht ausgeführt."
                )
            else:
                text = "\nOkay, ich lasse die Datei unverändert."
            async for e in self._say(text):
                yield e

        if self._interrupted:
            yield TurnEnd(self._cumulative, False, "success", "demo-session", aborted=True)
            return
        self._cumulative += COST_PER_TURN
        row = ModelUsageRow(
            self._model, 1200 * self._turns, 340 * self._turns, 800, 0, self._cumulative
        )
        yield TurnEnd(self._cumulative, False, "success", "demo-session", models=(row,))
