# V1 Runbook

## 一键启动

```bash
pnpm dev
```

默认行为：

- API：`http://0.0.0.0:8000`
- Web：`http://0.0.0.0:3000`

兼容说明：`pnpm run run:v1` 仍保留为旧命令别名，新文档和前端提示统一使用 `pnpm dev`。

可选环境变量：

```bash
API_HOST=0.0.0.0
API_PORT=8000
WEB_HOST=0.0.0.0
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
- 多顾问咨询：`http://localhost:3000/compare`
- 顾问发现：`http://localhost:3000/advisors`
- 创建顾问：`http://localhost:3000/advisors/new`
- 历史会话：`http://localhost:3000/history`
- 顾问详情：`http://localhost:3000/personas/steve-jobs`

可选环境变量：

```bash
cp .env.example .env

export LLM_PROVIDER=stub
export LLM_MODEL=stub-advisor-v1
```

说明：

- 一键启动默认绑定 `0.0.0.0`，方便真机或局域网设备访问
- 电脑本机仍可用 `http://localhost:3000` 打开前端
- 真机联调时，用电脑在局域网里的实际 IP 打开，例如 `http://192.168.1.23:3000`
- 未配置 `NEXT_PUBLIC_API_BASE_URL` 时，前端会按当前访问域名自动推导 API 地址，例如 `http://192.168.1.23:8000`
- 如果线上部署或端口不同，可以用 `NEXT_PUBLIC_API_BASE_URL` 覆盖 API 地址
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

- DeepSeek 在本项目中通过 OpenAI 兼容接口接入
- 关键点不是新增 `deepseek` provider，而是把 `OPENAI_BASE_URL` 指向 DeepSeek，并把 `OPENAI_API_FORMAT` 设为 `chat_completions`

## Semantic advisor router

语义顾问路由负责把用户问题匹配到更合适的顾问。前端首页会先调用 `POST /api/router`，再跳转到单聊或多顾问咨询；单聊页和多顾问页会展示「顾问匹配」说明与匹配信心。

### 路由环境变量

推荐默认配置：

```bash
ADVISOR_ROUTER_MODE=hybrid
ADVISOR_ROUTER_MIN_CONFIDENCE=0.78
ADVISOR_ROUTER_COMPARE_THRESHOLD=0.55
ADVISOR_ROUTER_MAX_AUTO_SWITCHES=1
ADVISOR_ROUTER_LLM_MODEL=
FOLLOW_UP_SUGGESTIONS_MODEL=

ADVISOR_CREATION_ENABLED=false
ADVISOR_CREATION_MODEL=

CORS_ALLOW_ORIGINS=
CORS_ALLOW_ORIGIN_REGEX=
```

字段说明：

- `ADVISOR_ROUTER_MODE`：路由模式。建议本地和线上默认使用 `hybrid`
- `ADVISOR_ROUTER_MIN_CONFIDENCE`：允许自动切换顾问的最低信心阈值
- `ADVISOR_ROUTER_COMPARE_THRESHOLD`：单聊匹配信心低于该值时，可推荐多顾问咨询
- `ADVISOR_ROUTER_MAX_AUTO_SWITCHES`：一次会话中最多自动切换顾问的次数
- `ADVISOR_ROUTER_LLM_MODEL`：只覆盖路由 rerank 使用的模型；留空时沿用当前 LLM provider 的默认模型
- `FOLLOW_UP_SUGGESTIONS_MODEL`：只覆盖聊天页推荐追问生成使用的模型；留空时沿用当前 LLM provider 的默认模型
- `ADVISOR_CREATION_ENABLED`：是否启用 H5 创建顾问功能；本地要体验创建流程时设为 `true`
- `ADVISOR_CREATION_MODEL`：只覆盖创建顾问工作流使用的模型；留空时沿用当前 LLM provider 的默认模型
- `CORS_ALLOW_ORIGINS`：后端允许的前端 Origin 精确列表，多个值用英文逗号分隔；留空时使用本地开发默认值
- `CORS_ALLOW_ORIGIN_REGEX`：后端允许的前端 Origin 正则；留空时默认允许 `localhost`、`127.0.0.1`、`0.0.0.0` 和常见局域网 IP 的 `3000` 端口

### 路由模式

- `rules`：只使用本地确定性规则和候选召回，不调用 LLM
- `hybrid`：先做候选召回，再在 `LLM_PROVIDER` 已配置为真实 provider 时使用 LLM rerank；如果 `LLM_PROVIDER=stub`，会自动退回确定性路由
- `llm`：预留/实验模式。常规开发和部署优先使用 `hybrid`

当前 LLM provider 支持 `stub`、`openai`、`anthropic`。DeepSeek 通过 OpenAI 兼容模式接入：

```bash
LLM_PROVIDER=openai
OPENAI_API_KEY=你的_DEEPSEEK_API_KEY
OPENAI_MODEL=deepseek-chat
OPENAI_BASE_URL=https://api.deepseek.com/v1
OPENAI_API_FORMAT=chat_completions
```

## 创建顾问

创建顾问功能把原项目的 Skill 生成思路改造成 H5 可用的 Agent Runtime 工作流：创建任务、读取参考链接、生成 `profile.json` 和 `SKILL.md`、校验、预览、发布。

启用方式：

```bash
ADVISOR_CREATION_ENABLED=true
ADVISOR_CREATION_MODEL=
```

本地流程：

1. 打开 `http://localhost:3000/advisors/new`，或从首页点击 `创建自己的顾问`
2. 在 `想创建谁？` 中输入人物、主题或顾问能力，例如 `李想` 或 `小红书增长顾问`
3. 可选填写 `希望 TA 主要帮你做什么？`
4. 如需提高质量，展开 `补充资料和高级设置`，补充参考链接、聚焦方向、适合/不适合问题和分类
5. 提交后进入 `/advisor-builds/<job_id>` 查看进度
6. 校验通过后点击发布
7. 发布后顾问写入 `examples/custom/<slug>-perspective/`，并自动刷新顾问缓存

后端接口：

```bash
POST /api/advisor-builds
GET /api/advisor-builds/{job_id}
GET /api/advisor-builds/{job_id}/events
POST /api/advisor-builds/{job_id}/publish
```

安全边界：

- 未设置 `ADVISOR_CREATION_ENABLED=true` 时接口返回 403
- 只写入 `runtime/advisor-builds/` 和 `examples/custom/`
- 发布前必须通过结构校验
- 不覆盖已有顾问目录
- 生成内容必须包含“基于公开资料/用户输入生成，不代表本人”的诚实边界

实现细节：

- 顾问创建现在由内部轻量 Agent Runtime 执行：`apps/api/app/agent_runtime/` 负责任务状态、事件、artifact 和顺序执行，`apps/api/app/advisor_builds/` 只保留顾问创建相关的 prompt、校验、发布和 workflow 逻辑
- 创建任务会写入 `runtime/advisor-builds/<job_id>/job.json`，服务启动时会自动恢复 `queued` / `running` 状态的未完成任务
- 英文或拼音名称会生成可读 slug；纯中文名称会生成稳定的 `advisor-<hash>` slug，避免每次随机变化
- 发布时先写入临时目录，再重命名到 `examples/custom/<slug>-perspective/`，避免半发布状态
- 重复点击发布不会覆盖其它顾问；已发布任务会返回同一个顾问详情地址
- 校验会检查 frontmatter、`name` 与 slug 一致性、`description`、一级标题、诚实边界和 `profile.json`

### V1.1 创建闭环字段

创建顾问请求支持以下增强字段，用于顾问发现、路由召回和边界提示：

- `best_for`：这个顾问最适合处理的问题类型，会用于用户确认页展示和路由加权
- `not_best_for`：这个顾问不支持或不建议处理的问题类型，用于边界提示和路由降权
- `categories`：顾问分类/标签，用于顾问发现页筛选和展示

生成的 `profile.json` 会包含以下 V1.1 字段：

- `categories`：规范化后的分类/标签
- `bestFor`：适合问题列表
- `notBestFor`：不适合问题列表
- `routingKeywords`：语义路由和候选召回使用的关键词
- `conversationStarters`：顾问详情页和聊天入口可展示的开场问题
- `qualityWarnings`：创建质量提示；当 `validation.ok=true` 时这些提示是非阻断的，可以发布但建议用户确认

### 创建顾问闭环 smoke check

1. 启动前设置 `ADVISOR_CREATION_ENABLED=true` 和 `LLM_PROVIDER=stub`
2. 打开 `http://localhost:3000/advisors/new`
3. 创建一个测试顾问；最小路径只填写 `想创建谁？`，增强路径可展开高级设置补充 best-fit / not-best-fit / categories
4. 提交后等待 `/advisor-builds/<job_id>` 进入 `等待确认`
5. 确认页面展示分类、最适合问题、不适合问题、开场问题和 warnings
6. 点击发布，并确认 `/personas/<slug>` 可以打开
7. 确认 `/advisors` 能发现该顾问，`/api/router` 能路由到该顾问，`/chat?persona=<slug>` 能进入并使用该顾问

### 本地 smoke checks

1. 启动前后端：

```bash
pnpm dev
```

2. 验证后端路由接口：

```bash
curl -s -X POST http://127.0.0.1:8000/api/router \
  -H 'Content-Type: application/json' \
  -d '{
    "question": "我在做 AI 产品，应该先优化体验还是先扩模型能力？",
    "mode": "single",
    "routeMode": "adaptive",
    "candidatePersonaSlugs": ["steve-jobs", "naval", "andrej-karpathy"]
  }'
```

预期结果：

- HTTP 200
- 返回 `primaryAdvisorSlug`、`confidence`、`reason`
- `reason` 可直接用于前端「顾问匹配」说明

3. 验证首页单聊入口：

- 打开 `http://localhost:3000/`
- 输入一个问题
- 点击 `先聊一位顾问`
- 预期跳转到 `/chat?...`，页面展示匹配到的顾问与「顾问匹配」说明

4. 验证首页多顾问入口：

- 返回首页并输入一个问题
- 点击 `多顾问咨询`
- 预期跳转到 `/advisors?mode=compare...`，页面保留问题，并让用户选择「系统智能推荐」或「手动选择顾问」
- 点击 `生成推荐顾问` 后确认推荐顾问组，再点击 `开始多顾问咨询`
- 预期跳转到 `/compare?...`，并使用路由选出的顾问组开始咨询

5. 验证会话连续性：

- 在单聊页继续追问，确认历史消息仍可追加
- 如果当前顾问不适合新问题，`adaptive` 模式可自动切换或给出切换建议
- 在多顾问咨询页点击某位顾问的 `继续和 ... 单聊`，确认进入单聊后会展示这位顾问在多顾问咨询中的历史回答，输入框保持空白，并且不会自动发送旧问题
- 打开 `/history`，确认进行中的单聊和多顾问咨询仍可回看

6. 验证 LLM 文本渲染：

- 让顾问返回包含 `- **重点**：说明` 或编号列表的答案
- 预期页面渲染为正常列表和加粗文本，不直接显示 Markdown 源码符号

## 运行 API 测试

```bash
PYTHONPATH=apps/api pytest apps/api/tests -q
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
2. 点击 `先聊一位顾问`，确认问题被带入 `/chat`，并展示顾问匹配说明
3. 返回首页，再点击 `多顾问咨询`，确认问题被带入 `/advisors?mode=compare...`
4. 在顾问发现页生成推荐顾问，点击 `开始多顾问咨询` 后进入 `/compare`
5. 在多顾问咨询页确认多个顾问回答已渲染
6. 点击任一 `继续和 ... 单聊`，确认跳到对应 `/chat?persona=...&compareHistory=...` 或 `/chat?persona=...&q=...`，并只展示该顾问相关历史记录
7. 打开 `/advisors`，确认顾问发现页可用
8. 打开 `/history`，确认历史和进行中的会话可用
9. 打开 `/personas/steve-jobs`，确认详情页与 `现在就和 TA 聊` 入口可用
