# Smart AfterSales AI

面向中小电商的智能售后客服与知识助手。系统优先命中售后 FAQ；复杂问题进入 RAG，经过分类过滤、BGE-M3 稠密与稀疏混合检索、Reranker 重排序和证据闸门后，再由 Qwen 生成带引用的回答。涉及订单的问题会融合模拟订单状态；低置信、投诉、法律或安全风险会转人工。

## 核心能力

- 售后 FAQ 快速命中，Redis 缓存失败时自动回退 MySQL
- 关键词业务分类与意图路由，保留原 BERT 分类组件作为可选扩展
- 直接检索、HyDE、子查询、回溯问题四种 RAG 策略
- BGE-M3 稠密 + 稀疏混合检索
- `bge-reranker-large` 重排序
- 业务分类和当前生效版本过滤
- 父子块召回与上下文补全
- 模拟订单事实查询、用户绑定和订单号脱敏
- 多轮会话状态：当前订单、上一轮分类和意图
- 生成前证据闸门与生成后承诺风险检查
- 答案引用、路由、分类和转人工原因
- FastAPI REST + WebSocket 流式输出
- 20 条业务用例路由评估

## 项目结构

```text
Smart AfterSales AI/
├── app.py                         # FastAPI 入口
├── after_sales/                   # 售后业务模块
│   ├── qa_service.py              # 主编排
│   ├── faq_service.py             # FAQ 与缓存
│   ├── order_service.py           # 模拟订单
│   ├── session_service.py         # 会话业务状态
│   ├── routing_service.py         # 分类与槽位识别
│   ├── rag_service.py             # RAG 策略
│   ├── evidence_gate.py           # 证据闸门
│   ├── handoff_service.py         # 转人工规则
│   └── prompts.py                 # Prompt
├── mysql_qa/                      # 原 MySQL / Redis / BM25 基础模块
├── rag_qa/
│   ├── core/                      # 向量库、分类、切分等
│   └── data/after_sales/          # 售后知识文档
├── data/after_sales/              # FAQ 与模拟订单种子数据
├── static/after_sales.html        # 售后页面
├── scripts/                       # 初始化、建库、检查和评估脚本
├── tests/                         # 单元与集成烟测
└── docs/                          # 技术方案、架构和实现状态
```

## 技术栈

```text
Python 3.10
FastAPI / Uvicorn / WebSocket
MySQL 8 / Redis / Milvus 2.4
jieba / BM25
BGE-M3 / bge-reranker-large
DashScope OpenAI-compatible API / Qwen
原生 HTML / CSS / JavaScript
```

## 运行环境

推荐使用 Python 3.10，并准备 MySQL 8、Redis 与 Milvus 2.4。其他版本的 Python 和基础设施也可按实际环境调整。

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## 本地配置

仓库不包含 `config.ini` 和模型权重。先创建本地配置：

```powershell
Copy-Item config.example.ini config.ini
```

按本机环境修改 MySQL、Redis 与 Milvus 地址。DashScope Key 推荐通过环境变量注入，而不是写入文件：

```powershell
$env:DASHSCOPE_API_KEY = "your-dashscope-api-key"
```

### 模型准备

将以下模型放到 `rag_qa/models/` 对应目录中（权重不随仓库分发）：

| 目录 | 模型 |
| --- | --- |
| `rag_qa/models/bge-m3` | `BAAI/bge-m3` |
| `rag_qa/models/bge-reranker-large` | `BAAI/bge-reranker-large` |

代码按本地目录加载模型，不会自动下载。

## 基础设施

默认连接：

```text
MySQL    localhost:3306
Redis    localhost:6379
Milvus   localhost:19530
```

本地 Docker 环境中 Milvus 相关容器包括：

```text
milvus-standalone
milvus-etcd
milvus-minio
milvus-redis
```

Redis 是 FAQ 缓存组件，连接失败时系统会回退 MySQL；Milvus 是售后 RAG 必需组件。

检查连接：

```powershell
python scripts\check_services.py
```

## 初始化数据

```powershell
python scripts\init_after_sales_db.py
```

该脚本只创建售后相关表并写入模拟数据，不修改已有业务表。

当前种子数据：

- 10 条售后 FAQ
- 3 个模拟订单
- 售后政策、物流、保修、发票和产品手册
- 一份用于验证版本过滤的过期政策

## 构建知识库

```powershell
python scripts\build_after_sales_kb.py
```

集合名称：

```text
aftersales_kb_v1
```

## 启动服务

```powershell
.\scripts\run_app.ps1
```

访问：

- 页面：<http://localhost:8080/>
- Swagger：<http://localhost:8080/docs>
- 健康检查：<http://localhost:8080/health>

等价命令：

```powershell
$env:HOST = "0.0.0.0"
$env:PORT = "8080"
python app.py
```

## API

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| `POST` | `/api/create_session` | 创建会话 |
| `GET` | `/api/categories` | 获取售后分类 |
| `POST` | `/api/query` | 非流式快捷查询 |
| `WS` | `/api/stream` | 流式问答 |
| `GET` | `/api/history/{session_id}` | 获取最近会话 |
| `DELETE` | `/api/history/{session_id}` | 清空会话 |
| `GET` | `/health` | 健康检查 |

WebSocket 事件：

- `start`：请求开始
- `token`：增量答案
- `end`：正常结束，附带路由、分类、引用和转人工信息
- `error`：异常结束

## 测试

运行单元测试：

```powershell
.\scripts\run_tests.ps1
```

运行本地接口和 WebSocket 烟测：

```powershell
python scripts\check_fastapi_app.py
```

运行售后检索烟测：

```powershell
python scripts\check_after_sales_rag.py
```

运行 20 条业务用例路由评估：

```powershell
python scripts\evaluate_20_cases.py
```

当前验证结果：

```text
单元测试              14/14 通过
20 条精确路由准确率    1.00
20 条架构覆盖通过率    1.00
20 条完整问答路由通过   1.00
20 条答案非空通过率     1.00
20 条期望引用通过率     1.00
20 条转人工判断通过率   1.00
```

## 文档

- [业务与技术方案](docs/01-technical-plan.md)
- [架构梳理](docs/02-architecture.md)
- [20 条业务用例](docs/03-test-cases.md)
- [用例走查与架构优化](docs/04-architecture-review.md)
- [详细技术方案](docs/05-detailed-technical-design.md)
- [实现状态](docs/06-implementation-status.md)
- [面试话术与问答手册](docs/07-interview-playbook.md)
- [20 条完整评估报告](docs/evaluation/full_20_report.md)
- [总体架构图](docs/architecture/smart_aftersales_architecture.png)
- [6 步主流程图](docs/architecture/smart_aftersales_main_flow.png)

## 当前边界

- 订单、退款和物流均为模拟数据，不执行真实交易。
- 当前只使用模拟用户 `demo-user`，未接入真实认证。
- 不包含真实客服坐席、支付和物流平台对接。
- CPU 环境下首次加载 BGE-M3 和 Reranker 需要等待。
- 20 条用例当前完成路由层评估，答案和引用质量仍需批量人工复核。
