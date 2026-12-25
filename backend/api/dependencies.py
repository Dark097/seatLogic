"""Lazy singleton runtime container shared by FastAPI routes."""

from __future__ import annotations

from api.sessions import SessionManager
from src.agents.nodes import SeatLogicNodes
from src.agents.workflow import build_workflow


class AppContainer:
    def __init__(self) -> None:
        self._nodes: SeatLogicNodes | None = None
        self._workflow = None
        self.sessions = SessionManager()

    @property
    def nodes(self) -> SeatLogicNodes:
        if self._nodes is None:
            self._nodes = SeatLogicNodes()
        return self._nodes

    @property
    def workflow(self):
        if self._workflow is None:
            self._workflow = build_workflow(nodes=self.nodes)
        return self._workflow


container = AppContainer()
