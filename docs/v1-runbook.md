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
export LLM_PROVIDER=stub
export LLM_MODEL=stub-advisor-v1
```

说明：

- 当前仓库默认使用 `stub` provider，方便本地开发和测试
- 如果后续要接真实模型供应商，可以在 `apps/api/app/llm/client.py` 里扩展 live provider
- 尚未配置真实 key 时，不需要设置 `OPENAI_API_KEY`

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
