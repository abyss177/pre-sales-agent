# AI 售前转化系统 · 后端

多 Agent 协同售前咨询系统后端：SDR 探需 → Pricing 报价 → Compliance 质检，LangGraph 编排。

## 技术栈

- Python 3.11+ · FastAPI · SQLAlchemy 2（异步）
- LangGraph 流程编排（SDR / Pricing / Compliance 三 Agent）
- LLM：OpenAI 兼容接口（默认 deepseek-v4-pro，可换）
- RAG：Chroma + 关键词检索兜底（Embedding 不可用自动降级）
- DB：开发用 SQLite，生产切 PostgreSQL

## 快速启动

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\pip install -r requirements.txt
.venv/Scripts/pip install -r requirements.txt

# 配置 LLM（复制 .env.example 为 .env 并填 key）
cp .env.example .env

# 启动（自动建表 + 种子数据）
.venv/Scripts/python -m uvicorn app.main:app --reload --port 8000
```

## 测试账号

| 账号 | 密码 | 角色 |
|---|---|---|
| admin | admin123 | 管理员 |
| manager | manager123 | 主管 |
| sales1 | sales123 | 销售 |
| qa1 | qa123 | 质检 |

## 核心接口

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/api/v1/session/init` | 初始化会话 |
| POST | `/api/v1/chat/send` | 发消息，走完整 Agent 流程 |
| POST | `/api/v1/chat/stream` | SSE 流式 |
| GET | `/api/v1/chat/history` | 历史消息 |
| POST | `/api/v1/admin/auth/login` | 后台登录 |
| GET | `/api/v1/admin/dashboard/*` | 看板（stats/funnel/alerts） |

## 已验证

- 登录认证 + JWT
- 完整对话流：`"我们是50人电商团队，想了解CRM"` → SDR 采集需求 → Pricing 算价 → Compliance 质检
- 报价计算：50人电商版 → 40000 × 0.85 = ¥34,000（批量 9 折 × 活动 9 折 = 0.81，触最低价 0.85）
- 质检：违禁词检测 / 价格准确性校验

## 已知限制（开发版取舍）

1. **Embedding**：默认 `text-embedding-3-small` 需要中转支持 `/embeddings`；不支持时自动降级关键词检索。要启用向量检索，把 `EMBEDDING_MODEL` 换成中转支持的模型或本地 sentence-transformers。
2. **数据库**：默认 SQLite；生产把 `DATABASE_URL` 改成 `postgresql+asyncpg://...` 即可（模型兼容）。
3. **异步任务**：文档处理用 FastAPI BackgroundTasks，Celery 接入点已预留（`tasks/` 函数独立数据库会话）。
4. **LLM 延时**：deepseek-v4-pro 是推理模型，个别请求偏慢；demo 可换 `deepseek-v4-flash` 更快。

## 目录结构

```
backend/app/
├── agents/       # SDR/Pricing/Compliance + LangGraph 编排
├── api/routes/   # 全部接口
├── core/         # 报价引擎/会话/知识库/意图分类
├── models/       # ORM 模型 + 接口定义
├── services/     # LLM/Embedding/向量库
├── tasks/        # 异步任务（预留 Celery）
├── data/         # 种子数据 + 产品语料
└── utils/        # 认证/日志
```
