"""Registro de tools que o agente pode chamar (formato compatível com OpenAI tool calling)."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from .team_data import TeamDataSource


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    parameters: dict
    func: Callable[..., Any]

    def schema(self) -> dict:
        return {
            "type": "function",
            "function": {"name": self.name, "description": self.description, "parameters": self.parameters},
        }


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        if tool.name in self._tools:
            raise ValueError(f"Tool duplicada: {tool.name}")
        self._tools[tool.name] = tool

    @property
    def names(self) -> list[str]:
        return list(self._tools)

    def schemas(self) -> list[dict]:
        return [t.schema() for t in self._tools.values()]

    def call(self, name: str, arguments: dict | None) -> dict:
        """Executa a tool e SEMPRE devolve um dict: o agente nunca quebra por erro de tool."""
        tool = self._tools.get(name)
        if tool is None:
            return {"ok": False, "erro": f"tool_inexistente: {name}"}
        try:
            return {"ok": True, "dados": tool.func(**(arguments or {}))}
        except TypeError as e:
            return {"ok": False, "erro": f"argumentos_invalidos: {e}"}
        except Exception as e:  # noqa: BLE001 - erro de tool vira resposta, não exceção
            return {"ok": False, "erro": f"falha_na_tool: {e}"}


SEM_PARAMETROS = {"type": "object", "properties": {}, "additionalProperties": False}


def criar_registro(fonte: TeamDataSource, relogio: Callable[[], datetime] | None = None) -> ToolRegistry:
    """Monta as tools do time a partir de uma fonte de dados."""
    agora = relogio or (lambda: datetime.now(UTC))
    limite = {"type": "integer", "minimum": 1, "maximum": 10, "description": "Quantidade de itens (padrão 3)"}

    r = ToolRegistry()
    r.register(Tool("info_time", "Informações gerais do time: nome, modalidade, cidade e ano de fundação.",
                    SEM_PARAMETROS, lambda: fonte.info()))
    r.register(Tool("proximos_jogos", "Próximas partidas do time, em ordem de data.",
                    {"type": "object", "properties": {"limite": limite}, "additionalProperties": False},
                    lambda limite=3: fonte.proximos_jogos(agora(), int(limite))))
    r.register(Tool("ultimos_resultados", "Resultados das partidas mais recentes, da mais nova para a mais antiga.",
                    {"type": "object", "properties": {"limite": limite}, "additionalProperties": False},
                    lambda limite=3: fonte.resultados(agora(), int(limite))))
    r.register(Tool("elenco", "Lista de jogadores do time com nick, nome e função.",
                    SEM_PARAMETROS, lambda: fonte.elenco()))
    r.register(Tool("buscar_jogador", "Detalhes de um jogador pelo nick ou nome.",
                    {"type": "object",
                     "properties": {"busca": {"type": "string", "description": "Nick ou nome do jogador"}},
                     "required": ["busca"], "additionalProperties": False},
                    lambda busca: fonte.jogador(busca) or {"encontrado": False}))
    r.register(Tool("curiosidades", "Curiosidades sobre o time.", SEM_PARAMETROS, lambda: fonte.curiosidades()))
    return r
