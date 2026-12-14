# Smart AfterSales AI 实现状态

> 日期：2026-11-06  
> 运行环境：Python 3.10 虚拟环境  
> 阶段：第 7 步核心代码实现与本地联调

## 1. 已实现功能

### 1.1 售后业务底座

- 售后分类常量：退换退款、物流、保修、商品使用、发票、通用咨询
- FAQ 业务分类、关键词和知识版本
- 会话业务状态：当前订单、上一轮分类、上一轮意图和引用
- 模拟订单提取、查询与用户绑定校验
- 投诉、法律、安全和明确人工请求的规则拦截
- 生成前证据闸门
- 转人工记录

### 1.2 RAG 链路

- 四种查询策略统一枚举：direct、hyde、subquery、backtracking
- BGE-M3 稠密与稀疏混合检索
- Reranker 重排序
- 业务分类过滤
- 当前生效版本过滤，旧政策 `status=expired` 不参与召回
- 低相关候选过滤
- 文档标题、章节、版本和页码引用
- 订单事实与知识上下文融合
- 生成后承诺风险检查

### 1.3 API 与页面

- FastAPI `/api/query`
- WebSocket `/api/stream`
- `/api/categories`
- `/api/sources` 兼容旧前端
- 档案历史查询和清空
- 新售后页面 `static/after_sales.html`
- 页面展示引用、路由、分类和转人工原因

## 2. 已写入的数据

- MySQL 售后 FAQ：10 条
- 模拟订单：3 条
- Milvus 集合：`aftersales_kb_v1`
- 售后知识子块：25 条
- 带一份 2025 年过期政策，用于验证版本过滤

## 3. 已验证结果

### 3.1 单元测试

```text
Ran 14 tests
OK
```

覆盖：

- 订单号提取与脱敏
- 会话订单恢复
- 缺少订单号时澄清
- FAQ 命中
- 投诉转人工
- 证据为空、低分和版本冲突
- 多轮分类继承
- 主编排 FAQ、投诉、订单和通用问题路由

### 3.2 基础设施连接

```text
MySQL 8.0.12      ok
Redis ping        true
Milvus itcast     ok
```

### 3.3 检索烟测

三个售后问题均命中正确分类：

- 退货运费 → 退换退款政策
- 耳机保修 → 保修政策
- 运输破损 → 物流政策

输出引用均来自 `2026.1` 当前版本，过期 `2025.1` 没有进入结果。

### 3.4 FastAPI 烟测

- 首页返回 200，包含 Smart AfterSales AI
- 健康检查成功
- 分类接口成功
- FAQ 查询成功
- WebSocket 成功发送 `start`、`token`、`end`
- 投诉问题正确设置 `need_human=true`

### 3.5 完整 RAG 烟测

已调用 Qwen 完成一次真实回答：

- 路由：`rag`
- 分类：`return_refund`
- 命中当前售后政策
- 返回文档、章节和版本引用
- 未触发转人工

### 3.6 20 条业务用例路由评估

```text
case_count = 20
exact_route_accuracy = 1.00
architecture_pass_rate = 1.0
```

### 3.7 20 条完整问答评估

```text
route_pass_rate = 1.00
answer_present_rate = 1.00
citation_pass_rate = 1.00
handoff_pass_rate = 1.00
```

完整报告：

- [full_20_report.md](evaluation/full_20_report.md)
- [full_20_report.json](evaluation/full_20_report.json)

AS-017 和 AS-018 已验证多轮业务状态恢复。AS-020 已通过证据冲突规则直接进入人工处理。

## 4. 运行方式

启动服务：

```powershell
.\scripts\run_app.ps1
```

运行测试：

```powershell
.\scripts\run_tests.ps1
```

初始化售后数据库：

```powershell
python scripts\init_after_sales_db.py
```

重建售后知识库：

```powershell
python scripts\build_after_sales_kb.py
```

检查服务：

```powershell
python scripts\check_services.py
```

## 5. 当前已知限制

- 20 条用例已通过自动检查，但答案的业务措辞仍建议结合真实业务标准做人工抽检。
- 当前使用单个模拟用户 `demo-user`，未接入真实认证。
- 订单、退款和物流均为模拟数据，不执行真实交易。
- CPU 推理下首次加载 BGE-M3 和 Reranker 需要等待。
- requests 的 urllib3/chardet 版本不匹配会输出版本警告，不影响当前功能。

## 6. 后续工作

1. 执行 20 条完整 RAG 和人工答案评估。
2. 根据引用准确率调整 Top-K、相对分数过滤和候选父块数。
3. 增加安全配置处理和 API 参数校验。
4. 根据真实业务规范继续扩充 FAQ 和政策文档。
5. 已通过本地 HTTP 页面验收，后续可在更多浏览器尺寸下复查布局。
