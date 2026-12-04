-- FanPulse AI · schema inicial (usado a partir da Fase 2/3)
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- Fãs cadastrados (Fase 3: memória e preferências)
CREATE TABLE IF NOT EXISTS fans (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    nome        TEXT,
    canal       TEXT NOT NULL DEFAULT 'web',        -- web | whatsapp | discord
    interesses  JSONB NOT NULL DEFAULT '{}'::jsonb,
    criado_em   TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Conversas e mensagens (histórico persistente e analytics do painel)
CREATE TABLE IF NOT EXISTS conversations (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    fan_id      UUID REFERENCES fans(id) ON DELETE SET NULL,
    iniciada_em TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS messages (
    id              BIGSERIAL PRIMARY KEY,
    conversation_id UUID NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    papel           TEXT NOT NULL CHECK (papel IN ('user', 'assistant', 'tool')),
    conteudo        TEXT NOT NULL,
    tools_usadas    TEXT[] NOT NULL DEFAULT '{}',
    criada_em       TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_messages_conversa ON messages (conversation_id, criada_em);

-- Base de conhecimento para RAG (Fase 2: notícias e conteúdos do time)
CREATE TABLE IF NOT EXISTS documents (
    id          BIGSERIAL PRIMARY KEY,
    fonte       TEXT NOT NULL,
    titulo      TEXT NOT NULL,
    conteudo    TEXT NOT NULL,
    publicado_em TIMESTAMPTZ,
    embedding   vector(1536)
);
CREATE INDEX IF NOT EXISTS idx_documents_embedding ON documents USING hnsw (embedding vector_cosine_ops);
