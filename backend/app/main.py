"""API HTTP do FanPulse."""
from __future__ import annotations

from collections import OrderedDict
from uuid import uuid4

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .config import Settings
from .factory import build_agent

settings = Settings.from_env()
agent = build_agent(settings)

app = FastAPI(title="FanPulse AI", version="0.1.0",
              description="Agente de IA para engajamento de fãs de e-sports.")
app.add_middleware(CORSMiddleware, allow_origins=list(settings.cors_origins), allow_methods=["*"], allow_headers=["*"])

# Histórico em memória por sessão (Fase 3: Postgres). Limitado para não crescer sem fim.
MAX_SESSOES, MAX_TURNOS = 500, 10
_sessoes: OrderedDict[str, list[dict]] = OrderedDict()


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    session_id: str | None = Field(default=None, max_length=64)


class ChatOut(BaseModel):
    reply: str
    session_id: str
    tools_used: list[str]
    demo_mode: bool


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "demo_mode": settings.demo_mode, "tools": agent.tools.names}


@app.post("/chat", response_model=ChatOut)
def chat(body: ChatIn) -> ChatOut:
    sid = body.session_id or uuid4().hex
    historico = _sessoes.pop(sid, [])
    resultado = agent.run(body.message, historico)
    historico += [{"role": "user", "content": body.message}, {"role": "assistant", "content": resultado.reply}]
    _sessoes[sid] = historico[-2 * MAX_TURNOS:]
    while len(_sessoes) > MAX_SESSOES:
        _sessoes.popitem(last=False)
    return ChatOut(reply=resultado.reply, session_id=sid, tools_used=resultado.tools_used,
                   demo_mode=settings.demo_mode)
