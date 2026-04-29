# V1 Runbook

## 启动前端

```bash
pnpm --filter web dev
```

## 启动后端

```bash
uvicorn app.main:app --reload --app-dir apps/api
```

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
