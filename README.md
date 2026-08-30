# 多 Agent 售前转化系统

AI 在官网接待客户：SDR 探需 → Pricing 报价 → Compliance 质检，高意向自动转人工，销售在后台接管，主管看转化漏斗。

## 项目结构

```
backend/             # FastAPI + LangGraph 后端
frontend/visitor/    # 访客端 React 前端（官网 + 聊天浮窗）
frontend/admin/      # 管理后台 React + Ant Design
ui-preview/          # UI 设计稿
docs/                # 产品文档
```

## 快速启动

```bash
# 终端 1 —— 后端
cd backend
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt
.venv/Scripts/python -m uvicorn app.main:app --reload --port 8000

# 终端 2 —— 访客端（官网）localhost:5173
cd frontend/visitor
npm install && npm run dev

# 终端 3 —— 管理后台 localhost:5174
cd frontend/admin
npm install && npm run dev
```

后端首次启动会自动建表并写入种子数据。`.env` 配置参考 `backend/.env.example`。

## 演示流程

```
访客端:  官网 → 点「免费试用」→ 聊天窗打开
       → 跟 AI 聊「60人电商团队」→ 探需 → 收到报价
       → 「接受报价」→「转人工」→ 会话进入转人工队列

管理后台: admin/admin123 登录 → 看板看漏斗/预警
       → 对话管理「转人工队列」接手 → 质检/报价/用户管理
```

## 核心架构

- 多 Agent：SDR（LLM 探需）→ Pricing（规则算价）→ Compliance（质检），LangGraph 编排
- 认证与权限：JWT + RBAC（admin/ops/sales/qa/manager）
- SSE 流式响应、审计日志、统一响应格式

## 测试账号

| 账号 | 密码 | 角色 |
|---|---|---|
| admin | admin123 | 管理员 |
| manager | manager123 | 主管 |
| sales1 | sales123 | 销售 |
| qa1 | qa123 | 质检 |

## LLM 配置

后端 `.env` 配置 `OPENAI_API_KEY` / `OPENAI_BASE_URL`，指向任一 OpenAI 兼容接口即可（演示默认 DeepSeek）。若 Embedding 接口不可用，RAG 自动降级为关键词检索。
