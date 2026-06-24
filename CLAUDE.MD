# CLAUDE.md

Instruções para o Claude trabalhar neste repositório. Leia antes de escrever ou alterar código.

---

## Contexto

MVP que transforma **áudio de fala** em um **documento estruturado** pronto pra uso, via API (sem frontend). Stack: Python 3.12 · FastAPI · GPT-4o · Docker · GitHub Actions. Arquitetura **hexagonal (Ports & Adapters)** guiada por **SOLID**.

A spec completa está em `spec_mvp_transcricao_estruturada.md` — ela é a fonte da verdade. Em caso de conflito entre este arquivo e a spec, a spec vence; aponte o conflito em vez de improvisar.

---

## Princípio nº 1 (não viole)

**A transcrição é commodity. A estruturação é o produto.**

O valor mora no `Template` que transforma a fala no documento certo. Não invista esforço em STT customizado. Não trate a transcrição como feature de destaque. Quando estiver em dúvida sobre onde caprichar, capriche na estruturação e na facilidade de adicionar/trocar templates.

---

## Regras de arquitetura (invioláveis)

1. **O núcleo é puro.** `domain/` e `application/` **não importam** `fastapi`, `openai` nem qualquer SDK/infra. Se você precisar importar isso no núcleo, parou — a dependência está invertida errado.
2. **Dependa de abstrações.** Casos de uso recebem `TranscriptionPort` e `StructuringPort` (interfaces), nunca implementações concretas. A injeção acontece na borda (`api/dependencies.py`).
3. **Novo documento = novo `Template`.** Adicionar suporte a um novo tipo de registro **nunca** deve exigir editar `ProcessAudioUseCase`. Se exigir, o design está errado.
4. **Adapters são substituíveis.** Trocar OpenAI por outro provedor deve afetar só `infrastructure/`, nada do núcleo.
5. **Camadas só apontam pra dentro:** `api` → `application` → `domain`. Nunca o contrário.

---

## SOLID na prática

- **S:** uma responsabilidade por módulo. Transcrição, estruturação, orquestração e API ficam separados. Não junte.
- **O:** estenda por novos `Template`/adapter, não por `if/else` crescendo dentro do caso de uso.
- **L:** toda implementação de um port deve ser intercambiável sem quebrar quem o usa.
- **I:** ports pequenos e focados (`transcribe`, `structure`). Nada de interface "AI" gorda.
- **D:** o caso de uso depende da abstração; o concreto é injetado.

---

## Convenções de código

- **Type hints obrigatórios** em tudo. Ports definidos com `typing.Protocol`.
- **`async`** nas operações de I/O (chamadas de API, handlers).
- **Pydantic** para DTOs de request/response (`api/schemas.py`) e para settings (`infrastructure/config.py`). Nunca leia `os.environ` espalhado pelo código — só via settings.
- **Structured outputs** do GPT-4o (`response_format` com JSON schema) para a estruturação. **Não** faça parsing com regex de texto livre.
- **Sem segredos no código.** `OPENAI_API_KEY` e afins só por env. `.env` no `.gitignore`; mantenha o `.env.example` atualizado.
- Nomes de identificadores em **inglês**; mensagens/textos de domínio podem ser em PT.
- `ruff` é o lint/format oficial. Rode antes de considerar pronto.

---

## Testes

- **Teste o núcleo com fakes**, não com a API real. Unit test de caso de uso **não faz rede** e **não gasta API**.
- Para os endpoints, use override de dependência do FastAPI injetando adapters fake.
- Cubra caminho feliz + erros de validação. **Não persiga 100% de cobertura** — é desperdício no MVP.
- Todo código novo de lógica vem com teste. PR sem teste de lógica não está pronto.

---

## O que NÃO fazer (guardrails de escopo)

Este projeto tende a sofrer de over-engineering. Resista ativamente:

- **NÃO** adicione banco de dados, ORM, migrations. O MVP é **stateless**.
- **NÃO** adicione autenticação, usuários ou multi-tenant.
- **NÃO** adicione fila, workers, Celery, processamento assíncrono em background.
- **NÃO** adicione cache, métricas elaboradas, feature flags, ou camadas de abstração "pro futuro".
- **NÃO** crie um frontend.
- **NÃO** generalize antes da terceira repetição. Espere o padrão aparecer.

Tudo isso está no roadmap (Fases 2–5) por um motivo: **fora do MVP**. Se algo parecer que "vai ser útil depois", a resposta padrão é não adicionar agora. Se você achar que uma dessas é realmente necessária, **pare e pergunte** antes de implementar.

---

## Git, PR e CI

- Commits pequenos e descritivos, no imperativo (`add structuring port`, não `added stuff`).
- A CI (`.github/workflows/ci.yml`) roda `ruff` + `pytest` em PR e build da imagem no `main`. Não quebre a CI; se quebrar, conserte antes de seguir.
- Antes de abrir PR: `ruff check .` limpo e `pytest` verde localmente.

---

## Quando em dúvida

1. **Prefira a solução mais simples** que resolve o caso real de hoje. Simplicidade > esperteza.
2. **Não adivinhe requisito de produto.** Os campos de um `Template` (quais informações extrair) são decisão de negócio validada com usuário — se não estiverem definidos, pergunte, não invente um schema "plausível".
3. **Explique trade-offs em vez de decidir sozinho** quando a escolha afeta arquitetura ou escopo.
4. Output direto e conciso. Mostre o código e o porquê das decisões não-óbvias; pule o resto.


---

## Instruções Específicas

1. Sempre que eu fizer uma pergunta, sua primeira mensagem deve começar falando meu nome (Gabriel)