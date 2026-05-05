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
pnpm --filter web dev -- --hostname 0.0.0.0
```

## 启动后端

```bash
uvicorn app.main:app --reload --app-dir apps/api --host 0.0.0.0 --port 8000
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

## 生产部署

当前推荐使用仓库自带的 `docker-compose.prod.yml`，避开服务器上已有的 `80` / `8000` 端口占用：

- Web：默认映射到 `13000`
- API：默认映射到 `18000`

启动方式：

```bash
cp .env.example .env
docker compose -f docker-compose.prod.yml up -d --build
```

生产必配项：

```bash
DEPLOY_WEB_PORT=13000
DEPLOY_API_PORT=18000
NEXT_PUBLIC_API_BASE_URL=http://你的服务器IP:18000
CORS_ALLOW_ORIGINS=http://你的服务器IP:13000
```

说明：

- `NEXT_PUBLIC_API_BASE_URL` 必须在前端构建前设置，否则前端会默认推导到当前主机的 `8000` 端口
- API CORS 线上必须显式放行前端地址，否则聊天、路由、顾问创建接口会被浏览器拦截
- Compose 已为 API 容器注入 `host.docker.internal:host-gateway`
- 如果你的 SearXNG 部署在同一台宿主机，容器内推荐用 `SEARXNG_BASE_URL=http://host.docker.internal:8888`
- 如果后端不是跑在容器里，而是直接跑宿主机进程，才适合用 `http://127.0.0.1:8888`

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

创建顾问功能把原项目的 Skill 生成思路改造成 H5 可用的 Agent Runtime 工作流：创建任务、读取参考链接、执行 research planner / executor / synthesizer、生成 `profile.json` 和 `SKILL.md`、校验、预览、发布。

### 创建顾问环境变量

推荐默认配置：

```bash
ADVISOR_CREATION_ENABLED=false
ADVISOR_CREATE_INTAKE_MODEL=
ADVISOR_CREATION_MODEL=
ADVISOR_DARWIN_LITE_ENABLED=true
ADVISOR_DARWIN_LITE_MIN_SCORE=78
ADVISOR_DARWIN_LITE_MODEL=
TAVILY_API_KEY=
# Same host deployment example: http://127.0.0.1:8888
# Same Docker network example: http://searxng:8080
SEARXNG_BASE_URL=http://45.152.66.126:8888
RESEARCH_HTTP_TIMEOUT_SECONDS=10
```

字段说明：

- `ADVISOR_CREATION_ENABLED`：是否启用 H5 创建顾问功能；本地要体验创建流程时设为 `true`
- `ADVISOR_CREATE_INTAKE_MODEL`：只覆盖 `/api/advisor-create/intake` 候选方向生成使用的模型；留空时沿用当前 LLM provider 的默认模型
- `ADVISOR_CREATION_MODEL`：只覆盖创建顾问工作流使用的模型；留空时沿用当前 LLM provider 的默认模型
- `ADVISOR_DARWIN_LITE_ENABLED`：是否启用顾问 Skill 的 Darwin Lite 自动增强；默认 `true`
- `ADVISOR_DARWIN_LITE_MIN_SCORE`：Darwin Lite 静态评分阈值；低于该值时会触发一次定向优化，默认 `78`
- `ADVISOR_DARWIN_LITE_MODEL`：只覆盖 Darwin Lite 优化使用的模型；留空时优先沿用 `ADVISOR_CREATION_MODEL`，再回退到当前 LLM provider 默认模型
- `TAVILY_API_KEY`：可选。配置后，顾问创建阶段的公网 research 会优先使用 Tavily Search；调用失败或无有效结果时自动降级为 DuckDuckGo
- `SEARXNG_BASE_URL`：可选。配置后，会把你自建的 SearXNG 结果也纳入公网 research 聚合，适合希望增加免费/开源搜索来源的场景。支持填写 `http://host:port` 或 `http://host:port/search`；当前测试环境可用地址是 `http://45.152.66.126:8888`。如果未来后端也部署在同一台服务器上，并且后端进程直接跑在宿主机，可直接填 `http://127.0.0.1:8888`；如果后端也放进 Docker 容器，则通常应改用同一网络内的服务名，例如 `http://searxng:8080`
- `RESEARCH_HTTP_TIMEOUT_SECONDS`：研究阶段外部 HTTP 请求超时，默认 `10`

## 创建顾问入口判断

- 页面入口：`/advisors/new`
- 新增接口：`POST /api/advisor-create/intake`
- 创建页先显式选择 `人物顾问` 或 `方向顾问`，不再依赖前端启发式猜测
- `人物顾问`：直接进入创建草稿确认
- `方向顾问`：优先返回 `1 个主推荐 + 2 个备选` 的新建方向候选，用户选择后再进入创建草稿确认
- 创建链路不会推荐现有顾问聊天，也不会改动 `/api/router`、`/chat`、`/compare` 的主咨询逻辑
- intake 在 `LLM_PROVIDER=stub`、模型调用异常、或模型返回非法 JSON 时，会自动回退到本地方向模板候选，不会阻断创建流程
- 创建页的候选方向卡片只展示方向说明和创建动作，不展示 Tavily、DuckDuckGo、SearXNG 等搜索引擎品牌
- 方向候选优先使用 LLM 生成更贴近 query 的中文方向名；fallback 时也会做 query-aware 命名，而不是直接复用固定模板名

启用方式：

```bash
ADVISOR_CREATION_ENABLED=true
ADVISOR_CREATE_INTAKE_MODEL=
ADVISOR_CREATION_MODEL=
ADVISOR_DARWIN_LITE_ENABLED=true
ADVISOR_DARWIN_LITE_MIN_SCORE=78
ADVISOR_DARWIN_LITE_MODEL=
```

本地流程：

1. 打开 `http://localhost:3000/advisors/new`，或从首页点击 `创建自己的顾问`
2. 先选择 `创建人物顾问` 或 `创建方向顾问`
3. 人物顾问：
   在 `想创建哪位人物顾问？` 中输入人物名或 `人物名（身份说明）`
4. 方向顾问：
   在 `你想创建什么方向顾问？` 中直接描述问题、场景和目标，例如 `我总是在加密货币里追涨杀跌，想做一个顾问帮我纠偏`
5. 可选填写第二个场景输入框，并按需展开 `补充资料和高级设置`
   - 可以继续补 `参考链接`
   - 可以把手工整理的一手摘要粘进 `补充资料文本`
   - 也可以直接上传 `txt / md / pdf / doc / docx` 资料文件
6. 点击 `开始判断并生成`
7. 如果是人物顾问，页面会直接进入 `初稿确认`；如果是方向顾问，页面会先展示 `1 个主推荐 + 2 个备选方向`
8. 选择方向后进入 `初稿确认`，继续补充字段，然后点击 `开始生成顾问`
9. 跳转 `/advisor-builds/<job_id>` 查看进度
10. 校验通过后点击发布
11. 发布后顾问写入 `examples/custom/<slug>-perspective/`，并自动刷新顾问缓存

后端接口：

```bash
POST /api/advisor-builds
POST /api/advisor-sources/upload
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

### 自动增强与研究产物

- 创建任务当前按这条 V2 主链路执行：
  - `source_ingest -> advisor_classify -> research_plan -> parallel_research -> research_summarize -> distill -> profile_generate -> synthesize_skill -> validate`
- `synthesize_skill` 之后会附加一层 Darwin Lite 静态评分与可选优化：
  - 按 `Frontmatter / 工作流 / 边界 / 检查点 / 具体性 / 资源 / 架构 / 人物还原` 八个维度打静态分
  - 分数低于 `ADVISOR_DARWIN_LITE_MIN_SCORE`，且当前不是 `stub` provider 时，会触发一次定向改写
  - 只有当优化后结构仍合法，且静态评分高于原稿，才会保留优化结果
  - 相关结果会落盘到 `darwin-lite.json`
- source ingest / slot plan / distill 阶段会额外写入这些工件：
  - `source-manifest.json`
  - `slot-plan.json`
  - `slot-results/*.json`
  - `slot-summary.json`
  - `distillation-summary.json`
- research 阶段会写入这些主工件：
  - `research-plan.json`
  - `research-sources.json`
  - `research-extractions.json`
  - `research-signals.json`
  - `research-score.json`
  - `research-summary.md`
- 三类顾问的 research 行为不同：
  - `public_figure`：默认启用公网 research，优先抓人物访谈、观点、长文资料，再补本地 heuristic 画像兜底
  - `topic_advisor`：默认启用公网 research，优先抓官方文档、经典框架、方法论说明和实践指南
  - `custom_or_fictional`：默认关闭公网 research，主要依赖用户输入、参考链接和示例信息生成
- 当前公网 research 至少会使用 DuckDuckGo 做基础网页检索；如果额外配置了 Tavily 或自建 SearXNG，也会一起纳入聚合。网络不可用时会降级成本地研究摘要，不会中断整个 build
- 公网 research 现在会做多源聚合：
  - 配置了 `TAVILY_API_KEY` 时，纳入 Tavily Search
  - 默认纳入 DuckDuckGo HTML 检索
  - 配置了 `SEARXNG_BASE_URL` 时，纳入自建 SearXNG（例如 `http://45.152.66.126:8888`，容器内仍监听 `8080`）
- 注意：这里的 `localhost / 127.0.0.1` 是以后端服务自身所在环境为准，不是以前端浏览器为准
- 结果会去重合并；Tavily 返回的摘要/正文会优先复用，减少二次抓页
- `/advisor-builds/<job_id>` 的 build detail 现在会展示：
  - 研究模式、研究质量、来源数量、草稿状态
  - `调研摘要`：已完成/降级的 slot，以及每个 slot 的 highlights
  - `提炼摘要`：`coreMentalModels`、`decisionHeuristics`、`voiceProfile`、`boundaryNotes`
  - 研究计划中的 `advisorType`、`publicWebEnabled`、`slots`
  - 质量评分中的 `coverageScore`、`sourceQualityScore`、`consistencyScore`、`specificityScore`、`hallucinationRisk`
  - research warnings，以及 `research_extract_degraded` / `synthesize_skill_fallback` / `darwin_optimize` 等日志信息
- `qualityWarnings` 会合并研究质量提醒和结构校验 warnings；即使 `validation.ok=true`，页面仍可能提示人工复核边界或补充资料

### intake 定向验证

1. 验证模糊需求分支会展示候选方向卡片，且不显示搜索引擎品牌：
   - 设置 `ADVISOR_CREATION_ENABLED=true` 和 `LLM_PROVIDER=stub`
   - 打开 `http://localhost:3000/advisors/new`
   - 在 `想创建谁？` 输入 `我想找一个更会做投资判断的人`
   - 点击 `开始判断并生成`
   - 预期页面进入候选方向选择态，出现 2-3 个候选方向卡片
   - 预期页面不显示 `Tavily`、`DuckDuckGo`、`SearXNG` 文案，只显示方向说明和创建动作
   - 自动化回归可运行：`pnpm --filter web test -- --run src/components/advisors/advisor-build-form.test.tsx`

2. 验证 intake 在 `stub` / 模型异常 / 非法 JSON 时会回退模板候选：
   - `stub` 场景：保持 `LLM_PROVIDER=stub`，重复上面的模糊需求输入；预期仍返回模板候选卡片而不是报错
   - 模型异常与非法 JSON 场景：运行 `PYTHONPATH=apps/api pytest apps/api/tests/test_llm_service.py apps/api/tests/test_advisor_create_intake_service.py apps/api/tests/test_advisor_create_intake_route.py -q`
   - 预期上述测试通过；其中覆盖 `stub` 模糊需求候选、模型调用异常返回 `None`、非法 JSON 返回 `None`、以及 service 层回退模板候选

### 顾问生命周期

发布后的自定义顾问支持完整生命周期管理：

- 快速编辑：修改名称、简介、分类、适合咨询、不适合处理、补充备注
- 重新调研并重建：创建一个新的 build 任务，先预览再决定是否重新发布
- 归档顾问：从活跃顾问列表移除，但保留历史记录

相关接口：

```bash
PATCH /api/personas/{slug}
POST /api/personas/{slug}/rebuild
DELETE /api/personas/{slug}
```

归档语义：

- 归档后顾问不会再出现在活跃发现页
- 已有历史记录仍可继续查看
- 不能再和已归档顾问发起新的单聊或新的多顾问咨询
- 本地历史会把顾问标签同步为 `已删除顾问（原：顾问名）`

### 单聊 / 多顾问跳转语义

- 首页直接提问：先调用 `POST /api/router`，再进入单聊或多顾问咨询
- 从顾问详情进入单聊：会带上 `source=persona-detail`，聊天页显示 `返回顾问详情`
- 从多顾问咨询切到单聊：会带上 `compareHistory=<session_id>&source=compare`
- 单聊页在 compare handoff 场景下会恢复这位顾问在多顾问咨询里的历史回答，但输入框保持空白，不会自动重发旧问题
- 历史会话始终按“一次完整单聊 / 一次完整多顾问咨询”为单位保存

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
3. 先做一个公开人物 smoke：输入 `段永平` 后提交
4. 建议同时补一段 `补充资料文本`，并上传 1 个小文件，确认 create flow 能同时接受 staged source 和手工文本
5. 等待 `/advisor-builds/<job_id>` 进入 `等待确认`，确认 build detail 展示研究质量、当前草稿状态、研究计划、`调研摘要` 和 `提炼摘要`
6. 在同一个 build detail 中确认可看到研究来源摘要；若当前网络不可用，也应看到降级提醒而不是整单失败
7. 再做一个主题顾问 smoke：例如 `Growth Framework Advisor` 或 `小红书增长顾问`
8. 确认这次 build detail 的研究计划类型为主题顾问，且 `publicWebEnabled` 仍为启用状态
9. 再做一个自定义顾问 smoke：例如 `我的内部策略顾问`，并在备注里写 `只基于团队方法论`
10. 确认 build detail 显示为自定义信息草稿，研究计划中的 `publicWebEnabled` 为关闭，页面仍能生成可发布预览
11. 任选一个校验通过的 build 点击发布，并确认 `/personas/<slug>` 可以打开
12. 确认 `/advisors` 能发现该顾问，`/api/router` 能路由到该顾问，`/chat?persona=<slug>` 能进入并使用该顾问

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
