<div align="center">

# consult-agent

<p align="center">
  <img src="assets/hero.gif" alt="consult-agent hero" />
</p>

**把顾问蒸馏、顾问路由、单聊、多顾问咨询和 Web 内顾问创建整合到一个可运行产品里。**

[快速开始](#快速开始) · [核心能力](#核心能力) · [项目结构](#项目结构) · [顾问创建-v2](#顾问创建-v2) · [测试](#测试)

[English](README_EN.md) · [日本語](README_JA.md) · [한국어](README_KO.md) · [Español](README_ES.md)

</div>

---

## 项目简介

`consult-agent` 是一个以“顾问”为核心的 AI 咨询应用。

它既保留了原始 `nuwa-skill` 项目的蒸馏思路，也把这套能力扩展成了完整的产品链路：

- 首页先做语义顾问路由，再进入单顾问聊天或多顾问咨询
- 支持顾问发现、顾问详情、历史记录
- 支持在 Web 内创建新顾问
- 创建流程会生成研究工件、`profile.json` 和 `SKILL.md`
- 公开人物、主题顾问、自定义顾问走不同的 research 策略
- 生成结果支持质量校验、Darwin Lite 优化和发布

当前主代码路径：

- 前端：`apps/web`
- 后端：`apps/api`
- 最准确的运行说明：`docs/v1-runbook.md`

## 核心能力

### 1. 语义顾问路由

- `POST /api/router` 负责把问题匹配到合适的顾问
- 首页会先路由，再跳到 `/chat` 或 `/compare`
- `/compare` 是多顾问咨询，不是静态对比表

### 2. 聊天与多顾问咨询

- `POST /api/chat` 生成顾问回复
- 支持带路由上下文自动切换顾问或建议切换
- `/chat` 和 `/compare` 各自保留独立的历史语义

### 3. Web 内创建顾问

- 页面入口：`/advisors/new`
- 支持 `人物顾问` 和 `方向顾问`
- 可输入参考链接、手工摘要文本、上传资料文件
- 创建结果会进入 build detail 页预览，再决定是否发布

### 4. 顾问创建 V2 研究链路

当前最新创建链路已经升级为 V2：

`source_ingest -> advisor_classify -> research_plan -> parallel_research -> research_summarize -> distill -> profile_generate -> synthesize_skill -> validate`

新链路的关键特性：

- staged source upload
- source manifest 和 slot plan
- slot 级并行 research
- graceful degradation
- slot summary / distillation summary
- distillation 反哺 `profile.json` 和 `SKILL.md`
- build detail 中可视化展示研究摘要和提炼摘要

## 快速开始

### 环境要求

- Node.js
- pnpm
- Python 3.11+

### 安装依赖

```bash
pnpm install
```

Python 依赖按后端当前使用方式安装即可，例如在你的虚拟环境里：

```bash
pip install -r apps/api/requirements.txt
```

### 启动项目

```bash
pnpm dev
```

默认会启动：

- Web: `http://0.0.0.0:3000`
- API: `http://0.0.0.0:8000`

常用页面：

- 首页：`http://localhost:3000`
- 顾问发现：`http://localhost:3000/advisors`
- 创建顾问：`http://localhost:3000/advisors/new`
- 多顾问咨询：`http://localhost:3000/compare`
- 历史记录：`http://localhost:3000/history`

## 配置

先复制环境变量模板：

```bash
cp .env.example .env
```

本地最小可运行配置通常是：

```bash
LLM_PROVIDER=stub
ADVISOR_CREATION_ENABLED=true
```

支持的 LLM provider：

- `stub`
- `openai`
- `anthropic`

DeepSeek 通过 OpenAI 兼容配置接入：

```bash
LLM_PROVIDER=openai
OPENAI_API_KEY=your_deepseek_key
OPENAI_MODEL=deepseek-chat
OPENAI_BASE_URL=https://api.deepseek.com/v1
OPENAI_API_FORMAT=chat_completions
```

更完整的环境变量说明见 [docs/v1-runbook.md](docs/v1-runbook.md)。

## 项目结构

```text
apps/
  api/   FastAPI backend
  web/   Next.js frontend
docs/
  v1-runbook.md   本地运行、配置、smoke check 主文档
examples/
  custom/         已发布自定义顾问
runtime/
  advisor-builds/ 运行时 build 工件
  advisor-sources/ staged 上传资料
```

## 顾问创建 V2

### 用户输入

创建页现在支持三类资料输入：

- `reference_urls`
- `source_texts`
- `source_ids`（由 staged file upload 产生）

文件上传接口：

```bash
POST /api/advisor-sources/upload
```

创建接口：

```bash
POST /api/advisor-builds
GET /api/advisor-builds/{job_id}
POST /api/advisor-builds/{job_id}/publish
```

### 主要工件

V2 创建链路会写出这些关键工件：

- `source-manifest.json`
- `slot-plan.json`
- `slot-results/*.json`
- `slot-summary.json`
- `distillation-summary.json`
- `research-plan.json`
- `research-sources.json`
- `research-extractions.json`
- `research-signals.json`
- `research-score.json`
- `research-summary.md`
- `profile.json`
- `SKILL.md`

### Build Detail 会展示什么

`/advisor-builds/<job_id>` 当前会展示：

- 当前步骤和发布状态
- 研究质量、来源数量、草稿状态
- `调研摘要`
- `提炼摘要`
- 研究计划与评分
- Darwin Lite 评分结果
- 来源摘要、生成日志、Skill 预览

## 测试

后端：

```bash
PYTHONPATH=apps/api pytest apps/api/tests -q
```

前端：

```bash
pnpm --filter web test
pnpm --filter web exec tsc --noEmit
pnpm --filter web build
```

仓库常用命令：

```bash
pnpm dev
PYTHONPATH=apps/api pytest apps/api/tests -q
pnpm --filter web test
pnpm --filter web exec tsc --noEmit
pnpm --filter web build
```

## 生产部署

推荐使用仓库内的：

```bash
docker compose -f docker-compose.prod.yml up -d --build
```

默认端口：

- Web: `13000`
- API: `18000`

部署时重点确认：

- `NEXT_PUBLIC_API_BASE_URL`
- `CORS_ALLOW_ORIGINS` 或 `CORS_ALLOW_ORIGIN_REGEX`
- `ADVISOR_CREATION_ENABLED`
- 真实 LLM provider 配置

## 文档

- 运行与配置： [docs/v1-runbook.md](docs/v1-runbook.md)
- V2 创建链路计划： [docs/superpowers/plans/2026-05-04-advisor-creation-v2-unified-research.md](docs/superpowers/plans/2026-05-04-advisor-creation-v2-unified-research.md)

## 背景

这个仓库来源于原始 `nuwa-skill` 蒸馏项目。现在它的主产品形态已经不是单纯的 skill 说明仓库，而是一个可运行的 AI 顾问应用。

如果你关心的是：

- 怎么跑起来
- 怎么配置模型
- 怎么创建顾问
- 怎么验证 V2 创建链路

优先看本 README 和 `docs/v1-runbook.md`。

## License

[MIT](LICENSE)
