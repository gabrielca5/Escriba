# Escriba

API que transforma **áudio de fala** em um **documento estruturado**, via OpenAI (transcrição + GPT-4o). MVP stateless, sem frontend — arquitetura hexagonal (Ports & Adapters) guiada por SOLID.

> A transcrição é commodity. O valor está na **estruturação**: a fala virar exatamente o documento que uma persona específica precisa, via `Template` plugável.

## Stack

Python 3.12 · FastAPI · OpenAI SDK · Pydantic v2 · Docker · GitHub Actions

## Como rodar

### Pré-requisito: configurar o `.env`

```bash
cp .env.example .env
```

Edite o `.env` e informe sua chave da OpenAI:

```
OPENAI_API_KEY=sk-sua-chave-aqui
```

### Opção 1 — Local

```bash
pip install -e ".[dev]"
uvicorn app.main:app --reload --port 8000
```

API em `http://localhost:8000` · docs interativas em `http://localhost:8000/docs`.

### Opção 2 — Docker

```bash
docker compose up --build
```

API em `http://localhost:8000`.

### Testar rapidamente

```bash
curl http://localhost:8000/health
curl http://localhost:8000/v1/templates
curl -X POST http://localhost:8000/v1/process \
  -F "audio=@caminho/para/audio.mp3" \
  -F "template_id=social_record"
```

## Endpoints

| Método | Rota | Descrição |
|---|---|---|
| `POST` | `/v1/process` | Recebe `audio` (arquivo) + `template_id`, devolve documento estruturado |
| `GET` | `/v1/templates` | Lista os templates disponíveis |
| `GET` | `/health` | Healthcheck |

## Rodando os testes

```bash
pip install -e ".[dev]"
pytest -v        # testes unitários (com fakes, sem rede) + integração
ruff check .      # lint
```

## Arquitetura

```
app/
├── domain/          # entidades + ports (Protocol) — sem FastAPI/OpenAI
├── application/      # use case + templates — sem FastAPI/OpenAI
├── infrastructure/   # adapters OpenAI + settings
└── api/              # rotas, schemas, injeção de dependência
```

Novo tipo de documento = novo `Template` em `app/application/templates/`, sem editar o caso de uso. Detalhes completos em [`.CLAUDE/spec.md`](.CLAUDE/spec.md) e [`CLAUDE.MD`](CLAUDE.MD).
