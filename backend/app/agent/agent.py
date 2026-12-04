"""Laço do agente: LLM decide, tools executam, LLM responde."""
from __future__ import annotations

import json
from dataclasses import dataclass, field

from .llm import LLMClient, LLMError
from .tools import ToolRegistry

SYSTEM_PROMPT = """Você é o assistente oficial de fãs do time {time}.
Responda em português do Brasil, de forma curta, simpática e precisa.
Regras:
- Para jogos, resultados, elenco, jogadores ou curiosidades, use SEMPRE as tools.
- Nunca invente datas, placares ou nomes.
- Se a tool não trouxer a informação, diga que não tem esse dado.
- Assuntos fora do time: responda em uma frase e volte ao tema do time."""

FALHA_LLM = "Estou com instabilidade para responder agora. Tente de novo em instantes."
LIMITE_PASSOS = "Não consegui concluir essa resposta. Pode reformular a pergunta?"


@dataclass
class AgentResult:
    reply: str
    tools_used: list[str] = field(default_factory=list)
    steps: int = 0


@dataclass
class FanAgent:
    llm: LLMClient
    tools: ToolRegistry
    team_name: str = "Equipe Demo"
    max_steps: int = 4

    def run(self, message: str, history: list[dict] | None = None) -> AgentResult:
        messages: list[dict] = [{"role": "system", "content": SYSTEM_PROMPT.format(time=self.team_name)}]
        messages += list(history or [])
        messages.append({"role": "user", "content": message})
        usadas: list[str] = []

        for passo in range(1, self.max_steps + 1):
            try:
                resp = self.llm.complete(messages, self.tools.schemas())
            except LLMError:
                return AgentResult(reply=FALHA_LLM, tools_used=usadas, steps=passo)

            if not resp.tool_calls:
                return AgentResult(reply=(resp.content or "").strip() or LIMITE_PASSOS, tools_used=usadas, steps=passo)

            messages.append({
                "role": "assistant",
                "content": resp.content,
                "tool_calls": [
                    {"id": tc.id, "type": "function",
                     "function": {"name": tc.name, "arguments": json.dumps(tc.arguments, ensure_ascii=False)}}
                    for tc in resp.tool_calls
                ],
            })
            for tc in resp.tool_calls:
                usadas.append(tc.name)
                resultado = self.tools.call(tc.name, tc.arguments)
                messages.append({"role": "tool", "tool_call_id": tc.id,
                                 "content": json.dumps(resultado, ensure_ascii=False, default=str)})

        return AgentResult(reply=LIMITE_PASSOS, tools_used=usadas, steps=self.max_steps)
