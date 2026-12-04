"""Configuração via variáveis de ambiente (veja .env.example)."""
from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    llm_api_key: str = ""
    llm_model: str = "gpt-4o-mini"
    llm_base_url: str = "https://api.openai.com/v1"
    team_data_path: str = ""
    cors_origins: tuple[str, ...] = ("*",)

    @property
    def demo_mode(self) -> bool:
        return not self.llm_api_key

    @classmethod
    def from_env(cls) -> Settings:
        origens = os.getenv("CORS_ORIGINS", "*")
        return cls(
            llm_api_key=os.getenv("LLM_API_KEY", ""),
            llm_model=os.getenv("LLM_MODEL", cls.llm_model),
            llm_base_url=os.getenv("LLM_BASE_URL", cls.llm_base_url),
            team_data_path=os.getenv("TEAM_DATA_PATH", ""),
            cors_origins=tuple(o.strip() for o in origens.split(",") if o.strip()),
        )
