# ResumeCopilot: 基于 Agent Workflow + RAG 的智能求职辅助平台

面向 **数据开发 / 大数据 / AI 应用开发** 方向求职者的端到端自动化求职辅助系统：

> 岗位 JD → 结构化画像 → 简历定制优化 → 多维量化评测 → （分数不达标则迭代优化）→  岗位定制模拟面试 → 自动评测复盘

## ✨ 核心特性（简历可直接复用）

| 模块 | 说明 | 技术栈 |
| --- | --- | --- |
| **Agent Workflow** | LangGraph 状态机编排，自动分支/循环 | Python · LangGraph |
| **JD 解析 Agent** | 将自然语言 JD 解析为结构化 JSON 画像 | LLM (DeepSeek/通义千问) |
| **简历生成 Agent** | 基于 RAG 召回的简历样本，生成岗位定制简历 | RAG · Chroma |
| **简历评测 Agent** | 4 维度量化打分 + 扣分点 + 优化建议 | LLM 结构化输出 |
| **智能面试 Agent** | 8 阶段状态机 + WebSocket 实时对话，支持常规/压力面 | FastAPI WebSocket |
| **面试评测 Agent** | 技术 / 项目 / 表达 三维打分与针对性补题建议 | LLM |
| **RAG 知识库** | BGE-M3 向量化 + Chroma；内置简历样本 & 面试题库 | sentence-transformers |
| **工程化** | MySQL 持久化 · Redis 会话缓存 · Docker 一键部署 | Docker Compose |

## 🏗️ 系统架构

```
┌─────────────────────────────── Frontend (Vue3 + Element Plus)
│                                    │
│                        REST / WebSocket
│                                    ▼
├─────────────────────────────── FastAPI 接口层
│                                    │
├─────────────────────────────── LangGraph 工作流层
│  [analyze_jd → generate_resume → review_resume → (loop or interview)
│                                        → interview_flow → eval_interview → final_report]
│                                    │
├─────────────────────────────── 5 个独立 Agent
│   JD · Resume · Review · Interview · Evaluation
│                                    │
├─────────────────────────────── RAG 知识库层
│   BGE-M3 · Chroma (resume_samples / interview_questions)
│                                    │
└─────────────────────────────── 存储层
    MySQL (resume / interview_session / interview_message / interview_report)
    Redis (会话缓存)
```

## 🚀 快速开始

### 方式一：Docker Compose（推荐）

```bash
cp .env.example .env
# 编辑 .env，填入 DEEPSEEK_API_KEY
docker compose up -d --build
# 前端: http://localhost:5173
# 后端 API: http://localhost:8000
# Swagger:   http://localhost:8000/docs
```

### 方式二：本地开发

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env           # 填入 DEEPSEEK_API_KEY
# 需要本地已启动 MySQL 3306 / Redis 6379，或跳过数据库测试
export APP_ENV=development
python -m app.main            # 访问 http://localhost:8000/docs
# 前端：直接用浏览器打开 frontend/index.html
```

## 📚 主要 API

| Method | Path | 作用 |
| --- | --- | --- |
| POST | `/api/jd/analyze` | 解析 JD 为结构化画像 |
| POST | `/api/resume/generate` | 单步：生成简历 + 评测 |
| POST | `/api/resume/review` | 单步：评测已有简历 |
| POST | `/api/workflow/run` | **一键端到端 LangGraph 工作流** |
| WS | `/ws/interview` | **实时模拟面试 WebSocket** |
| GET | `/api/info` | 系统信息 + Mermaid 流程图 |
| GET | `/api/rag/count` | RAG 库存统计 |
| POST | `/api/rag/seed?force=true` | 重新写入种子知识库 |

## 🧠 面试话术（可直接用于项目讲解）

1. **为什么这是真正的 Agent 项目？** 不是简单 Prompt 调用：LangGraph 管理全局状态，节点按业务逻辑自动分支（分数≥阈值进面试，否则循环优化），多个职责解耦的 Agent 协作。

2. **RAG 解决了什么核心问题？** 通用大模型对大数据岗位的术语/场景不够专业。私有知识库（简历样本库 + 面试题库）通过向量相似度召回贴近岗位的上下文，显著提升输出质量与可落地性。

3. **迭代优化的工程闭环？** resume → review → optimize → review，每一轮把上一轮扣分点反向注入 prompt 重新生成，最多循环 N 次，直到分数达到阈值或达到最大迭代。

4. **量化评测的意义？** 用 4 维度评分替代"主观感觉还行"，使得候选人和 AI 之间有一个可迭代的目标函数，面试环节同理采用三维打分。

## 🗂️ 项目结构

```
app/
├── agents/            # 5 个独立 Agent
│   ├── jd_agent.py         JD 解析
│   ├── resume_agent.py     简历生成
│   ├── review_agent.py     简历评测
│   ├── interview_agent.py  状态机模拟面试
│   └── eval_agent.py       面试复盘
├── config/            # 配置中心
├── core/              # LLM 封装 / 数据库 / Prompt Helper
├── models/            # SQLAlchemy ORM
├── rag/               # Chroma 向量库 + 种子数据
├── routers/           # FastAPI 路由
├── schemas/           # Pydantic 输入/输出模型
├── services/          # 数据库持久化服务
├── workflow/          # LangGraph 端到端工作流
└── main.py            # 入口
frontend/              # Vue3 + Element Plus 单页应用
scripts/init.sql       # MySQL 初始化脚本
docker-compose.yml     # 一键部署
```

## ✅ 完成度

- **P0（可上线 MVP）**：JD 解析 / 简历生成 / 简历评测 / 基础模拟面试 —— 已完成
- **P1（简历主力亮点）**：LangGraph 多 Agent 工作流 / RAG 知识库 / 岗位题库动态召回 / 完整面试状态机与自动复盘 —— 已完成
- **P2（差异化加分）**：WebSocket 实时流式面试 / Docker 容器化部署 / 历史记录管理 —— 已完成

## ⚙️ 可扩展方向

- 新增 `笔试 Agent`：根据 JD 生成编程选择题 / SQL 题，自动批改
- 新增 `岗位匹配 Agent`：批量 JD × 候选人简历，自动排序与匹配度分析
- 向量库升级到 Qdrant / Milvus，支撑更大规模题库与简历样本
- 引入 LLM-as-a-Judge 把评测能力做得更精细、可对比
