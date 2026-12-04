"""Clientes de LLM.

- OpenAICompatibleClient: qualquer provedor com a API /chat/completions (OpenAI, Groq,
  OpenRouter, Ollama...). Sem dependências externas.
- DemoLLM: "LLM" de regras, sem chave de API, que segue o mesmo protocolo de tool calling.
  Serve para a demo pública e para testar o laço do agente.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Protocol

from .team_data import normalizar


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    arguments: dict


@dataclass(frozen=True)
class LLMResponse:
    content: str | None = None
    tool_calls: list[ToolCall] = field(default_factory=list)


class LLMClient(Protocol):
    def complete(self, messages: list[dict], tools: list[dict]) -> LLMResponse: ...


class LLMError(RuntimeError):
    pass


@dataclass
class OpenAICompatibleClient:
    api_key: str
    model: str = "gpt-4o-mini"
    base_url: str = "https://api.openai.com/v1"
    timeout: float = 30.0
    temperature: float = 0.3

    def complete(self, messages: list[dict], tools: list[dict]) -> LLMResponse:
        corpo = {"model": self.model, "messages": messages, "temperature": self.temperature}
        if tools:
            corpo["tools"] = tools
        req = urllib.request.Request(
            self.base_url.rstrip("/") + "/chat/completions",
            data=json.dumps(corpo).encode(),
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                dados = json.loads(resp.read())
        except urllib.error.HTTPError as e:
            raise LLMError(f"HTTP {e.code} do provedor de LLM") from e
        except (urllib.error.URLError, TimeoutError) as e:
            raise LLMError(f"Falha de rede ao chamar o LLM: {e}") from e
        return parse_openai_response(dados)


def parse_openai_response(dados: dict) -> LLMResponse:
    msg = dados["choices"][0]["message"]
    chamadas = []
    for tc in msg.get("tool_calls") or []:
        bruto = tc["function"].get("arguments") or "{}"
        try:
            args = json.loads(bruto) if isinstance(bruto, str) else dict(bruto)
        except json.JSONDecodeError:
            args = {}
        chamadas.append(ToolCall(id=tc["id"], name=tc["function"]["name"], arguments=args))
    return LLMResponse(content=msg.get("content"), tool_calls=chamadas)


# ───────────────────────────── modo demo ─────────────────────────────

# Ordem importa: "jogadores" precisa ser testado antes de "joga"/"jogo".
INTENCOES = [
    (("elenco", "jogadores", "lineup", "line-up", "escalacao"), "elenco"),
    (("resultado", "ganhou", "perdeu", "placar", "venceu"), "ultimos_resultados"),
    (("proximo", "quando", "agenda", "joga", "jogo"), "proximos_jogos"),
    (("curiosidade", "historia", "fato"), "curiosidades"),
    (("quem e", "sobre o time", "fundado", "cidade"), "info_time"),
]


def _formatar(nome: str, resultado: dict) -> str:
    if not resultado.get("ok"):
        return "Tive um problema para buscar essa informação agora. Pode tentar de novo?"
    d = resultado["dados"]
    if nome == "proximos_jogos":
        if not d:
            return "Não há partidas agendadas no momento."
        linhas = [f"• {p['data'][:10]} às {p['data'][11:16]}: contra {p['adversario']} ({p['campeonato']})" for p in d]
        return "Próximos jogos:\n" + "\n".join(linhas)
    if nome == "ultimos_resultados":
        if not d:
            return "Ainda não há resultados registrados."
        return "Últimos resultados:\n" + "\n".join(f"• {p['adversario']}: {p['resultado']}" for p in d)
    if nome == "elenco":
        return "Elenco atual:\n" + "\n".join(f"• {j['nick']} ({j['nome']}): {j['funcao']}" for j in d)
    if nome == "buscar_jogador":
        if d.get("encontrado") is False:
            return "Não encontrei esse jogador no elenco."
        return f"{d['nick']} é {d['nome']}, {d['funcao']} do time ({d['nacionalidade']})."
    if nome == "curiosidades":
        return "Curiosidades:\n" + "\n".join(f"• {c}" for c in d)
    if nome == "info_time":
        return f"{d['nome']} joga {d['modalidade']}, é de {d['cidade']} e foi fundado em {d['fundacao']}."
    return json.dumps(d, ensure_ascii=False)


@dataclass
class DemoLLM:
    """Escolhe uma tool por palavras-chave e redige a resposta a partir do resultado."""

    jogadores: list[str] = field(default_factory=list)
    _contador: int = 0

    def complete(self, messages: list[dict], tools: list[dict]) -> LLMResponse:
        ultima = messages[-1]
        if ultima["role"] == "tool":
            chamada = next(tc for m in reversed(messages) if m["role"] == "assistant" and m.get("tool_calls")
                           for tc in m["tool_calls"] if tc["id"] == ultima["tool_call_id"])
            return LLMResponse(content=_formatar(chamada["function"]["name"], json.loads(ultima["content"])))

        texto = normalizar(ultima.get("content") or "")
        disponiveis = {t["function"]["name"] for t in tools}
        for nick in self.jogadores:
            if normalizar(nick) in texto.split() and "buscar_jogador" in disponiveis:
                return self._chamar("buscar_jogador", {"busca": nick})
        for palavras, tool in INTENCOES:
            if tool in disponiveis and any(p in texto for p in palavras):
                return self._chamar(tool, {})
        return LLMResponse(content=(
            "Oi! Sou o assistente do time. Posso te contar os próximos jogos, os últimos resultados, "
            "o elenco, detalhes de um jogador ou curiosidades. O que você quer saber?"))

    def _chamar(self, nome: str, args: dict) -> LLMResponse:
        self._contador += 1
        return LLMResponse(tool_calls=[ToolCall(id=f"demo_{self._contador}", name=nome, arguments=args)])
