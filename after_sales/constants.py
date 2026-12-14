"""Stable domain constants shared by the API, knowledge base and UI."""

CATEGORY_LABELS = {
    "general": "通用咨询",
    "return_refund": "退换退款",
    "logistics": "物流配送",
    "warranty": "保修售后",
    "product_usage": "商品使用",
    "invoice": "发票服务",
}

VALID_CATEGORIES = frozenset(CATEGORY_LABELS)

ROUTE_GREETING = "greeting"
ROUTE_GENERAL = "general"
ROUTE_FAQ = "faq"
ROUTE_RAG = "rag"
ROUTE_ORDER_RAG = "order_rag"
ROUTE_CLARIFY = "clarify"
ROUTE_HANDOFF = "handoff"

STRATEGY_DIRECT = "direct"
STRATEGY_HYDE = "hyde"
STRATEGY_SUBQUERY = "subquery"
STRATEGY_BACKTRACKING = "backtracking"

LEGACY_STRATEGY_ALIASES = {
    "直接检索": STRATEGY_DIRECT,
    "假设问题检索": STRATEGY_HYDE,
    "HyDE": STRATEGY_HYDE,
    "子查询检索": STRATEGY_SUBQUERY,
    "回溯问题检索": STRATEGY_BACKTRACKING,
}

HANDOFF_REASONS = {
    "EXPLICIT_HUMAN": "用户明确要求人工客服",
    "COMPLAINT_OR_LEGAL": "问题涉及投诉、法律或重大客诉风险",
    "SAFETY_RISK": "问题涉及人身或财产安全风险",
    "UNRESOLVED_CONFLICT": "用户描述与售后政策存在无法自动确认的冲突",
    "NO_EVIDENCE": "没有检索到可支持回答的业务依据",
    "LOW_CONFIDENCE": "检索证据置信度不足",
    "POLICY_VERSION_CONFLICT": "检索到互相冲突的政策版本",
    "ORDER_NOT_FOUND": "订单不存在或无法验证",
    "ORDER_ACCESS_DENIED": "当前用户无权访问该订单",
    "REQUIRED_ORDER_FIELD_MISSING": "订单必要字段不完整",
}
