# ai-consult agent Notes

## Project Shape

- This repository now contains both the original skill assets and the ai-consult agent workspace.
- `apps/api` is the FastAPI backend.
- `apps/web` is the H5/Next.js frontend.
- `docs/v1-runbook.md` is the canonical local runbook for startup, LLM config, semantic routing, and smoke checks.

## Current V1 Product Facts

- `POST /api/router` performs semantic advisor routing before the user enters chat or multi-advisor consultation.
- `POST /api/chat` generates advisor answers and can use routing context to auto-switch or suggest another advisor.
- Homepage direct questions call the semantic router first, then navigate to `/chat` or `/compare`.
- `/compare` is a multi-advisor consultation flow, not a pure comparison table.
- From `/compare`, clicking a specific advisor opens `/chat?persona=...&compareHistory=...`; the chat page restores that advisor's prior compare answers and waits for a new user question. It must not resend the old compare question automatically.
- LLM markdown-like output is rendered by `apps/web/src/components/chat/markdown-message.tsx`; do not use `dangerouslySetInnerHTML` for model text.
- Advisor creation is backed by the internal lightweight runtime in `apps/api/app/agent_runtime/`.
- Created advisor profiles can include `categories`, `bestFor`, `notBestFor`, `routingKeywords`, `conversationStarters`, and `qualityWarnings`; routing must preserve user-provided hints and strongly demote `notBestFor` matches.

## LLM Configuration

- Supported providers: `stub`, `openai`, `anthropic`.
- DeepSeek is configured through OpenAI-compatible settings:
  - `LLM_PROVIDER=openai`
  - `OPENAI_MODEL=deepseek-chat`
  - `OPENAI_BASE_URL=https://api.deepseek.com/v1`
  - `OPENAI_API_FORMAT=chat_completions`
- Router settings live in `.env.example` and are documented in `docs/v1-runbook.md`.
- Chat follow-up suggestion chips use `/api/chat/follow-ups`; `FOLLOW_UP_SUGGESTIONS_MODEL` can override only that lightweight LLM call.

## Common Commands

```bash
pnpm dev
PYTHONPATH=apps/api pytest apps/api/tests -q
pnpm --filter web test
pnpm --filter web build
pnpm --filter web exec tsc --noEmit
```

## Local Network Startup

- `pnpm dev` binds both API and Web to `0.0.0.0` by default for phone/LAN testing.
- `pnpm run run:v1` is kept only as a legacy alias; prefer `pnpm dev` in new docs and UI copy.
- In browser runtime, `apps/web/src/lib/api.ts` derives the API base from the current page host and port `8000` unless `NEXT_PUBLIC_API_BASE_URL` is set.
- FastAPI allows local and common private-LAN frontend origins on port `3000` by default; override with `CORS_ALLOW_ORIGINS` or `CORS_ALLOW_ORIGIN_REGEX` when deploying.

## Editing Notes

- Preserve Chinese UI copy unless the user explicitly asks otherwise.
- Keep single-chat and compare history semantics separate.
- When changing frontend conversation behavior, update both `src/app/chat/page.test.tsx` and `src/app/compare/page.test.tsx` if the bridge between compare and chat changes.
