# V1 Runbook

## 一键启动

```bash
pnpm run run:v1
```

默认行为：

- API：`http://127.0.0.1:8000`
- Web：`http://127.0.0.1:3000`

可选环境变量：

```bash
API_HOST=127.0.0.1
API_PORT=8000
WEB_HOST=127.0.0.1
WEB_PORT=3000
```

## 启动前端

```bash
pnpm --filter web dev
```

## 启动后端

```bash
uvicorn app.main:app --reload --app-dir apps/api
```

## 关键页面

- 首页：`http://localhost:3000/`
- 单顾问聊天：`http://localhost:3000/chat`
- 多顾问对比：`http://localhost:3000/compare`
- 顾问详情：`http://localhost:3000/personas/steve-jobs`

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

说明：

- 现在 Playwright 会自动拉起本地前端服务，不需要手动先启动 `localhost:3000`

## 推荐验收顺序

1. 打开首页，输入一个问题
2. 点击 `和一位顾问聊聊`，确认问题被带入 `/chat`
3. 返回首页，再点击 `让几位顾问一起看看`，确认问题被带入 `/compare`
4. 在会诊页确认多个顾问回答已渲染
5. 点击任一 `继续和 ... 深聊`，确认跳到对应 `/chat?persona=...&q=...`
6. 打开 `/personas/steve-jobs`，确认详情页与 `现在就和 TA 聊` 入口可用
