# FanPulse AI

Plataforma de engajamento de fãs de e-sports com um **agente de IA** no centro. O agente responde sobre jogos, resultados, elenco e curiosidades do time usando *tool calling*, sem inventar dados. As próximas fases trazem memória do fã, notícias via RAG e um painel com o que a torcida pergunta.

> 🚧 **Em construção, Fase 1 de 4.** Os dados atuais são de um **time fictício** ("Equipe Demo"), usados para demonstração.

## Por que este projeto

Chatbots de fãs costumam ser listas de respostas prontas, que não sabem o placar de ontem nem o próximo jogo. Aqui o modelo de linguagem decide **qual ferramenta chamar** e responde apenas com o que a ferramenta devolveu. Esse é o mesmo padrão de agentes que uso em produção, aplicado a um domínio aberto e demonstrável.

## Arquitetura

```mermaid
flowchart LR
    U[Fã<br/>web · WhatsApp · Discord] --> API[FastAPI<br/>/chat]
    API --> AG[FanAgent<br/>laço de tool calling]
    AG <--> LLM{{LLM<br/>OpenAI-compatível<br/>ou modo demo}}
    AG --> T[ToolRegistry]
    T --> D[(Fonte de dados do time<br/>JSON → API de e-sports)]
    T -.Fase 2.-> R[(RAG de notícias<br/>Postgres + pgvector)]
    API -.Fase 3.-> M[(Memória do fã<br/>e analytics)]
```

| Peça | O que faz |
|---|---|
| `FanAgent` | Monta o contexto, chama o LLM, executa as tools pedidas e devolve a resposta. Tem limite de passos e trata falhas do provedor. |
| `ToolRegistry` | Tools no formato de *function calling* da OpenAI. Nunca lança exceção: erro de tool vira resposta estruturada. |
| `TeamDataSource` | Interface da fonte de dados. Hoje lê um JSON; na Fase 2 ganha uma implementação com dados reais, sem mexer no agente. |
| `DemoLLM` | Um "LLM" de regras que segue o mesmo protocolo de tool calling. A demo roda sem chave de API e os testes cobrem o laço completo. |

## Rodando

**Sem Docker (modo demo, sem custo):**

```bash
cd backend
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

```bash
curl -X POST localhost:8000/chat -H "Content-Type: application/json" \
     -d '{"message": "Quando é o próximo jogo?"}'
```

**Com Docker** (API + Postgres com pgvector):

```bash
cp .env.example .env   # coloque LLM_API_KEY para usar um LLM de verdade
docker compose up --build
```

A documentação interativa da API fica em `http://localhost:8000/docs`.

## Testes

```bash
cd backend && pytest -q
```

Os testes cobrem a fonte de dados, o registro de tools, o laço do agente (com um LLM roteirizado), falhas do provedor, o limite de passos, o parser da resposta da OpenAI e o modo demo de ponta a ponta. O CI roda lint e testes a cada push.

## Roadmap

- [x] **Fase 1 · Fundação:** agente com tool calling, API, modo demo, testes, Docker e CI
- [ ] **Fase 2 · Agente com dados reais:** API de e-sports, RAG de notícias (pgvector) e chat no site (React + Tailwind)
- [ ] **Fase 3 · Fã e painel:** cadastro e memória do fã, histórico no Postgres e dashboard de perguntas, picos e sentimento
- [ ] **Fase 4 · Canais e deploy:** WhatsApp e Discord, deploy público e demo online

## Stack

Python 3.12 · FastAPI · LLM com tool calling (qualquer provedor compatível com OpenAI) · PostgreSQL + pgvector · Docker · GitHub Actions · pytest · ruff

---

Desenvolvido por **Cassio Maia** · [Portfólio](https://maia-cassio.github.io/Portifolio/) · [LinkedIn](https://www.linkedin.com/in/cassio-maia-n)
