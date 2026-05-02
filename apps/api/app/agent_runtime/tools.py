from __future__ import annotations

from collections.abc import Callable
from typing import Any


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, Callable[..., Any]] = {}

    def register(self, name: str, tool: Callable[..., Any]) -> None:
        if not name.strip():
            raise ValueError("Tool name is required.")
        self._tools[name] = tool

    def call(self, name: str, *args: object, **kwargs: object) -> Any:
        if name not in self._tools:
            raise KeyError(f"Unknown runtime tool: {name}")
        return self._tools[name](*args, **kwargs)
