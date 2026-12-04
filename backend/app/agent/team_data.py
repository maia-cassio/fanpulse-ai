"""Fonte de dados do time.

Na Fase 1 os dados vêm de um JSON fictício. Na Fase 2 entra uma implementação que
busca dados reais em uma API de e-sports, mantendo a mesma interface.
"""
from __future__ import annotations

import json
import unicodedata
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Protocol

DEMO_PATH = Path(__file__).resolve().parent.parent / "data" / "demo_team.json"


def normalizar(texto: str) -> str:
    """Minúsculas, sem acentos e sem espaços extras (para buscas tolerantes)."""
    sem_acento = unicodedata.normalize("NFD", texto or "")
    sem_acento = "".join(c for c in sem_acento if unicodedata.category(c) != "Mn")
    return " ".join(sem_acento.lower().split())


class TeamDataSource(Protocol):
    def info(self) -> dict: ...
    def proximos_jogos(self, agora: datetime, limite: int = 3) -> list[dict]: ...
    def resultados(self, agora: datetime, limite: int = 3) -> list[dict]: ...
    def elenco(self) -> list[dict]: ...
    def jogador(self, busca: str) -> dict | None: ...
    def curiosidades(self) -> list[str]: ...


@dataclass
class JsonTeamData:
    """Implementação baseada em arquivo JSON."""

    path: Path = DEMO_PATH
    _dados: dict = field(init=False, repr=False)

    def __post_init__(self) -> None:
        self._dados = json.loads(Path(self.path).read_text(encoding="utf-8"))

    def info(self) -> dict:
        return dict(self._dados["time"])

    def _partidas(self) -> list[dict]:
        partidas = [dict(p, _dt=datetime.fromisoformat(p["data"])) for p in self._dados["partidas"]]
        return sorted(partidas, key=lambda p: p["_dt"])

    @staticmethod
    def _limpar(p: dict) -> dict:
        return {k: v for k, v in p.items() if not k.startswith("_")}

    def proximos_jogos(self, agora: datetime, limite: int = 3) -> list[dict]:
        futuras = [p for p in self._partidas() if p["_dt"] > agora]
        return [self._limpar(p) for p in futuras[: max(1, limite)]]

    def resultados(self, agora: datetime, limite: int = 3) -> list[dict]:
        passadas = [p for p in self._partidas() if p["_dt"] <= agora and p.get("resultado")]
        return [self._limpar(p) for p in reversed(passadas[-max(1, limite):])]

    def elenco(self) -> list[dict]:
        return [dict(j) for j in self._dados["elenco"]]

    def jogador(self, busca: str) -> dict | None:
        alvo = normalizar(busca)
        if not alvo:
            return None
        for j in self._dados["elenco"]:
            if alvo in (normalizar(j["nick"]), normalizar(j["nome"])) or alvo in normalizar(j["nome"]).split():
                return dict(j)
        return None

    def curiosidades(self) -> list[str]:
        return list(self._dados["curiosidades"])
