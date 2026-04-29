# V1 Runbook

## 启动前端

```bash
pnpm --filter web dev
```

## 启动后端

```bash
uvicorn app.main:app --reload --app-dir apps/api
```

可选环境变量：

```bash
cp .env.example .env

export LLM_PROVIDER=stub
export LLM_MODEL=stub-advisor-v1
```

说明：

- 当前支持 3 种 provider：
  - `stub`
  - `openai`
  - `anthropic`
- 所有模型配置建议写入仓库根目录 `.env`
- 尚未配置真实 key 时，使用 `stub` 即可

推荐 `.env`：

```bash
LLM_PROVIDER=stub
LLM_TIMEOUT_SECONDS=30

OPENAI_API_KEY=
OPENAI_MODEL=gpt-4.1-mini
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_API_FORMAT=responses

ANTHROPIC_API_KEY=
ANTHROPIC_MODEL=claude-3-5-sonnet-latest
ANTHROPIC_BASE_URL=https://api.anthropic.com/v1
ANTHROPIC_VERSION=2023-06-01
```

如果使用 DeepSeek，推荐这样配：

```bash
LLM_PROVIDER=openai
LLM_TIMEOUT_SECONDS=30

OPENAI_API_KEY=你的_DEEPSEEK_API_KEY
OPENAI_MODEL=deepseek-chat
OPENAI_BASE_URL=https://api.deepseek.com/v1
OPENAI_API_FORMAT=chat_completions
```

说明：

- DeepSeek 当前更适合通过 OpenAI 兼容接口接入
- 关键点不是新增 `deepseek` provider，而是把 `OPENAI_BASE_URL` 指向 DeepSeek，并把 `OPENAI_API_FORMAT` 设为 `chat_completions`

## 运行 API 测试

```bash
pytest apps/api/tests -v
```

## 运行 Web 测试

```bash
pnpm --filter web test
```

## 运行 Playwright 验证

```bash
pnpm --filter web exec playwright test
```
