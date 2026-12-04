from datetime import UTC, datetime

import pytest

from app.agent.agent import FALHA_LLM, LIMITE_PASSOS, FanAgent
from app.agent.llm import DemoLLM, LLMError, LLMResponse, ToolCall, parse_openai_response
from app.agent.team_data import JsonTeamData, normalizar
from app.agent.tools import Tool, ToolRegistry, criar_registro

AGORA = datetime(2026, 12, 4, 12, 0, tzinfo=UTC)


@pytest.fixture
def fonte():
    return JsonTeamData()


@pytest.fixture
def registro(fonte):
    return criar_registro(fonte, relogio=lambda: AGORA)


class Roteiro:
    """LLM falso que devolve respostas pré-definidas e guarda o que recebeu."""

    def __init__(self, *respostas):
        self.respostas = list(respostas)
        self.recebido = []

    def complete(self, messages, tools):
        self.recebido.append([dict(m) for m in messages])
        r = self.respostas.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


# ───────── dados do time ─────────

def test_proximos_jogos_ordenados_e_futuros(fonte):
    jogos = fonte.proximos_jogos(AGORA, limite=2)
    assert [j["adversario"] for j in jogos] == ["Time Delta", "Time Épsilon"]
    assert all("_dt" not in j for j in jogos)


def test_resultados_do_mais_recente_para_o_mais_antigo(fonte):
    res = fonte.resultados(AGORA, limite=3)
    assert [r["adversario"] for r in res] == ["Time Gama", "Time Beta", "Time Alfa"]


def test_busca_de_jogador_tolerante(fonte):
    assert fonte.jogador("VEXA")["nome"] == "Vanessa Exaltação"
    assert fonte.jogador("antonio")["nick"] == "tonhao"
    assert fonte.jogador("ninguem") is None
    assert fonte.jogador("  ") is None


def test_normalizar():
    assert normalizar("  Próximo   JOGO ") == "proximo jogo"


# ───────── registro de tools ─────────

def test_schemas_no_formato_openai(registro):
    nomes = [s["function"]["name"] for s in registro.schemas()]
    assert nomes == ["info_time", "proximos_jogos", "ultimos_resultados", "elenco", "buscar_jogador", "curiosidades"]
    assert all(s["type"] == "function" for s in registro.schemas())


def test_tool_nunca_lanca_excecao(registro):
    assert registro.call("nao_existe", {}) == {"ok": False, "erro": "tool_inexistente: nao_existe"}
    assert registro.call("buscar_jogador", {})["erro"].startswith("argumentos_invalidos")
    r = ToolRegistry()
    r.register(Tool("quebra", "x", {}, lambda: 1 / 0))
    assert r.call("quebra", {})["erro"].startswith("falha_na_tool")


def test_tool_duplicada(registro):
    with pytest.raises(ValueError):
        registro.register(Tool("elenco", "x", {}, lambda: None))


# ───────── laço do agente ─────────

def test_agente_executa_tool_e_responde(registro):
    llm = Roteiro(LLMResponse(tool_calls=[ToolCall("c1", "proximos_jogos", {"limite": 1})]),
                  LLMResponse(content="Próximo jogo: Time Delta."))
    res = FanAgent(llm=llm, tools=registro).run("quando joga?")
    assert res.reply == "Próximo jogo: Time Delta."
    assert res.tools_used == ["proximos_jogos"]
    assert res.steps == 2
    ultima = llm.recebido[1][-1]
    assert ultima["role"] == "tool" and ultima["tool_call_id"] == "c1" and "Time Delta" in ultima["content"]


def test_agente_inclui_system_e_historico(registro):
    llm = Roteiro(LLMResponse(content="ok"))
    hist = [{"role": "user", "content": "oi"}, {"role": "assistant", "content": "olá"}]
    FanAgent(llm=llm, tools=registro, team_name="Time X").run("e aí?", hist)
    enviadas = llm.recebido[0]
    assert enviadas[0]["role"] == "system" and "Time X" in enviadas[0]["content"]
    assert enviadas[1:3] == hist and enviadas[-1] == {"role": "user", "content": "e aí?"}


def test_agente_trata_falha_do_llm(registro):
    res = FanAgent(llm=Roteiro(LLMError("fora")), tools=registro).run("oi")
    assert res.reply == FALHA_LLM


def test_agente_respeita_limite_de_passos(registro):
    loop = [LLMResponse(tool_calls=[ToolCall(f"c{i}", "elenco", {})]) for i in range(5)]
    res = FanAgent(llm=Roteiro(*loop), tools=registro, max_steps=3).run("elenco")
    assert res.reply == LIMITE_PASSOS and res.tools_used == ["elenco"] * 3


def test_parse_resposta_openai():
    dados = {"choices": [{"message": {"content": None, "tool_calls": [
        {"id": "x", "type": "function", "function": {"name": "elenco", "arguments": "{}"}},
        {"id": "y", "type": "function", "function": {"name": "buscar_jogador", "arguments": "não-json"}}]}}]}
    r = parse_openai_response(dados)
    assert [t.name for t in r.tool_calls] == ["elenco", "buscar_jogador"]
    assert r.tool_calls[1].arguments == {}


# ───────── modo demo ponta a ponta ─────────

@pytest.mark.parametrize("pergunta,tool,trecho", [
    ("Quando é o próximo jogo?", "proximos_jogos", "Time Delta"),
    ("Qual foi o último resultado?", "ultimos_resultados", "Time Gama"),
    ("Quem está no elenco?", "elenco", "kairo"),
    ("Quais são os jogadores?", "elenco", "zaza"),
    ("me fala da vexa", "buscar_jogador", "AWPer"),
    ("conta uma curiosidade", "curiosidades", "Bit"),
])
def test_modo_demo(registro, fonte, pergunta, tool, trecho):
    agente = FanAgent(llm=DemoLLM(jogadores=[j["nick"] for j in fonte.elenco()]), tools=registro)
    res = agente.run(pergunta)
    assert res.tools_used == [tool]
    assert trecho in res.reply


def test_modo_demo_saudacao(registro):
    res = FanAgent(llm=DemoLLM(), tools=registro).run("oi")
    assert res.tools_used == [] and "próximos jogos" in res.reply
