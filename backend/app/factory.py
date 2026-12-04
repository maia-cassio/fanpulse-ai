"""Monta o agente a partir da configuração (sem depender do FastAPI)."""
from __future__ import annotations

from pathlib import Path

from .agent.agent import FanAgent
from .agent.llm import DemoLLM, LLMClient, OpenAICompatibleClient
from .agent.team_data import DEMO_PATH, JsonTeamData
from .agent.tools import criar_registro
from .config import Settings


def build_agent(settings: Settings) -> FanAgent:
    fonte = JsonTeamData(Path(settings.team_data_path) if settings.team_data_path else DEMO_PATH)
    llm: LLMClient
    if settings.demo_mode:
        llm = DemoLLM(jogadores=[j["nick"] for j in fonte.elenco()])
    else:
        llm = OpenAICompatibleClient(api_key=settings.llm_api_key, model=settings.llm_model,
                                     base_url=settings.llm_base_url)
    return FanAgent(llm=llm, tools=criar_registro(fonte), team_name=fonte.info()["nome"])
