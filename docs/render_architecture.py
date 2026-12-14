"""Render the Smart AfterSales AI architecture as PNG and editable SVG."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch


ROOT = Path(__file__).resolve().parent
OUT_DIR = ROOT / "architecture"
OUT_DIR.mkdir(parents=True, exist_ok=True)

WIDTH = 2600
HEIGHT = 1600

BG = "#F3F6FB"
INK = "#17233D"
MUTED = "#5E6C84"
BORDER = "#D8E2F0"
WHITE = "#FFFFFF"
BLUE = "#2563EB"
CYAN = "#0891B2"
GREEN = "#0F9F7A"
ORANGE = "#E38100"
PURPLE = "#7357D8"
RED = "#D84A4A"
SLATE = "#64748B"

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"

fig = plt.figure(figsize=(26, 16), dpi=120, facecolor=BG)
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, WIDTH)
ax.set_ylim(HEIGHT, 0)
ax.axis("off")


def panel(x, y, w, h, accent, number, title, subtitle=""):
    shadow = FancyBboxPatch(
        (x + 4, y + 5),
        w,
        h,
        boxstyle="round,pad=0,rounding_size=22",
        linewidth=0,
        facecolor="#B7C4D9",
        alpha=0.18,
        zorder=0,
    )
    body = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0,rounding_size=22",
        linewidth=1.4,
        edgecolor=BORDER,
        facecolor=WHITE,
        alpha=0.82,
        zorder=1,
    )
    ax.add_patch(shadow)
    ax.add_patch(body)
    ax.add_patch(
        FancyBboxPatch(
            (x + 18, y + 15),
            46,
            34,
            boxstyle="round,pad=0,rounding_size=10",
            linewidth=0,
            facecolor=accent,
            zorder=3,
        )
    )
    ax.text(
        x + 41,
        y + 32,
        number,
        ha="center",
        va="center",
        fontsize=14,
        color=WHITE,
        weight="bold",
        zorder=4,
    )
    ax.text(
        x + 78,
        y + 31,
        title,
        ha="left",
        va="center",
        fontsize=18,
        color=INK,
        weight="bold",
        zorder=4,
    )
    if subtitle:
        ax.text(
            x + w - 22,
            y + 31,
            subtitle,
            ha="right",
            va="center",
            fontsize=11.5,
            color=MUTED,
            zorder=4,
        )


def box(
    x,
    y,
    w,
    h,
    title,
    lines,
    accent=BLUE,
    fill="#FFFFFF",
    title_size=18,
    detail_size=12.5,
    badge=None,
):
    ax.add_patch(
        FancyBboxPatch(
            (x + 3, y + 4),
            w,
            h,
            boxstyle="round,pad=0,rounding_size=16",
            linewidth=0,
            facecolor="#9EACC2",
            alpha=0.12,
            zorder=1,
        )
    )
    ax.add_patch(
        FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle="round,pad=0,rounding_size=16",
            linewidth=1.5,
            edgecolor=accent,
            facecolor=fill,
            zorder=3,
        )
    )
    ax.add_patch(
        FancyBboxPatch(
            (x, y),
            7,
            h,
            boxstyle="round,pad=0,rounding_size=4",
            linewidth=0,
            facecolor=accent,
            zorder=4,
        )
    )
    text_x = x + 23
    if badge:
        ax.add_patch(
            FancyBboxPatch(
                (x + 18, y + 15),
                34,
                34,
                boxstyle="circle,pad=0.2",
                linewidth=0,
                facecolor=accent,
                zorder=5,
            )
        )
        ax.text(
            x + 35,
            y + 32,
            str(badge),
            ha="center",
            va="center",
            fontsize=12,
            color=WHITE,
            weight="bold",
            zorder=6,
        )
        text_x = x + 63
    ax.text(
        text_x,
        y + 30,
        title,
        ha="left",
        va="center",
        fontsize=title_size,
        color=INK,
        weight="bold",
        zorder=6,
    )
    line_y = y + 58
    for line in lines:
        if line:
            ax.text(
                x + 23,
                line_y,
                line,
                ha="left",
                va="top",
                fontsize=detail_size,
                color=MUTED,
                linespacing=1.25,
                zorder=6,
            )
        line_y += 24


def pill(x, y, w, text, color):
    ax.add_patch(
        FancyBboxPatch(
            (x, y),
            w,
            31,
            boxstyle="round,pad=0,rounding_size=14",
            linewidth=1,
            edgecolor=color,
            facecolor=color + "14",
            zorder=6,
        )
    )
    ax.text(
        x + w / 2,
        y + 15.5,
        text,
        ha="center",
        va="center",
        fontsize=11.5,
        color=color,
        weight="bold",
        zorder=7,
    )


def arrow(points, color=BLUE, dashed=False, width=2.6, label=None, label_pos=0.5):
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    line_style = (0, (7, 5)) if dashed else "solid"
    if len(points) > 2:
        ax.plot(
            xs[:-1],
            ys[:-1],
            color=color,
            linewidth=width,
            linestyle=line_style,
            solid_capstyle="round",
            zorder=2,
        )
    final_style = (0, (7, 5)) if dashed else "solid"
    ax.annotate(
        "",
        xy=points[-1],
        xytext=points[-2],
        arrowprops=dict(
            arrowstyle="-|>",
            color=color,
            lw=width,
            linestyle=final_style,
            shrinkA=0,
            shrinkB=0,
            mutation_scale=18,
        ),
        zorder=3,
    )
    if label:
        idx = max(1, min(len(points) - 1, int((len(points) - 1) * label_pos)))
        x1, y1 = points[idx - 1]
        x2, y2 = points[idx]
        lx = (x1 + x2) / 2
        ly = (y1 + y2) / 2
        ax.text(
            lx,
            ly - 3,
            label,
            ha="center",
            va="center",
            fontsize=10.5,
            color=color,
            weight="bold",
            bbox=dict(boxstyle="round,pad=0.35", fc=BG, ec="none", alpha=0.96),
            zorder=8,
        )


# Header
ax.add_patch(
    FancyBboxPatch(
        (40, 24),
        2520,
        104,
        boxstyle="round,pad=0,rounding_size=24",
        linewidth=0,
        facecolor="#EAF1FF",
        zorder=0,
    )
)
ax.add_patch(
    FancyBboxPatch(
        (40, 24),
        12,
        104,
        boxstyle="round,pad=0,rounding_size=6",
        linewidth=0,
        facecolor=BLUE,
        zorder=1,
    )
)
ax.text(
    76,
    59,
    "Smart AfterSales AI",
    ha="left",
    va="center",
    fontsize=31,
    color=INK,
    weight="bold",
)
ax.text(
    78,
    96,
    "面向中小电商的智能售后客服与知识助手  ·  项目总体架构 v1.1",
    ha="left",
    va="center",
    fontsize=15,
    color=MUTED,
)

# Legend
legend_y = 66
ax.plot([1810, 1868], [legend_y, legend_y], color=BLUE, linewidth=3.2)
ax.text(1880, legend_y, "同步请求主链路", fontsize=12, color=MUTED, va="center")
ax.plot(
    [2080, 2138],
    [legend_y, legend_y],
    color=PURPLE,
    linewidth=3.2,
    linestyle=(0, (7, 5)),
)
ax.text(2150, legend_y, "数据 / 离线链路", fontsize=12, color=MUTED, va="center")

# 01 Client and access
panel(40, 145, 2520, 178, BLUE, "01", "用户与接入层", "HTTP + WebSocket")
box(
    70,
    198,
    330,
    92,
    "消费者",
    ["政策咨询 · 物流进度 · 多轮追问"],
    accent=CYAN,
    badge="A",
)
box(
    425,
    198,
    330,
    92,
    "客服人员",
    ["标准答案 · 政策引用 · 转接建议"],
    accent=CYAN,
    badge="B",
)
box(
    780,
    198,
    360,
    92,
    "知识运营 / 管理员",
    ["文档入库 · 评测 · 健康检查"],
    accent=PURPLE,
    badge="C",
)
box(
    1300,
    190,
    540,
    108,
    "FastAPI 服务层",
    ["REST：会话 / 历史 / 分类 / 订单", "WebSocket：流式回答与结束事件"],
    accent=BLUE,
)
box(
    1990,
    190,
    530,
    108,
    "统一响应",
    ["答案 + 引用来源 + 意图分类 + 转人工建议", "流式事件：start / token / end / error"],
    accent=GREEN,
)
arrow([(400, 244), (1300, 244)], BLUE, width=3.0)
arrow([(755, 244), (1300, 244)], BLUE, width=3.0)
arrow([(1140, 244), (1300, 244)], PURPLE, dashed=True, width=2.2)
arrow([(1840, 244), (1990, 244)], BLUE, width=3.0, label="响应")

# 02 Orchestration
panel(40, 350, 2520, 248, SLATE, "02", "会话编排与分流层", "先快后慢 · 按意图选择成本最低的路径")
box(
    70,
    395,
    390,
    160,
    "请求预处理",
    ["参数与分类校验", "最近 5 轮历史 + 会话业务状态", "固定问候 / 快捷回复"],
    accent=SLATE,
    badge="1",
)
box(
    505,
    395,
    475,
    160,
    "IntegratedQASystem",
    ["统一问答编排与回退", "订单号识别与并行取数", "记录答案、引用、转接状态"],
    accent=BLUE,
    badge="2",
)
box(
    1025,
    388,
    500,
    174,
    "FAQ 快速通道",
    ["Redis 缓存 → BM25 / jieba", "MySQL 售后 FAQ 命中", "阈值 ≥ 0.85 直接返回"],
    accent=GREEN,
    badge="3",
)
box(
    1570,
    388,
    950,
    174,
    "业务路由器",
    [
        "意图路由：通用问题 / 售后专业问题",
        "会话上下文 + 业务分类过滤",
        "缺订单号 / 多订单 → 澄清",
        "订单事实与知识检索并行准备",
    ],
    accent=ORANGE,
    badge="4",
)
arrow([(460, 477), (505, 477)], BLUE)
arrow([(980, 477), (1025, 477)], BLUE)
arrow([(1525, 477), (1570, 477)], BLUE, label="未命中")
arrow(
    [
        (1275, 562),
        (1275, 327),
        (2320, 327),
        (2320, 298),
    ],
    GREEN,
    width=2.8,
    label="命中直接返回",
)
arrow(
    [
        (1630, 298),
        (1630, 337),
        (742, 337),
        (742, 395),
    ],
    BLUE,
    width=3.0,
)

# 03 Business capabilities
panel(40, 630, 2520, 430, PURPLE, "03", "业务能力与 RAG 核心链路", "动态事实 + 静态知识 · 证据先于生成")
box(
    70,
    678,
    420,
    330,
    "模拟订单服务",
    [
        "订单号提取与用户绑定",
        "订单状态 / 物流 / 售后截止时间",
        "结构化事实，不与知识库混淆",
        "异常或无权访问 → 转人工",
    ],
    accent=CYAN,
    badge="5",
)
box(
    525,
    678,
    480,
    330,
    "意图识别 + 查询规划",
    [
        "通用问题 → 直接调用 LLM",
        "专业问题 → 执行 RAG",
        "读取业务分类过滤条件",
        "按问题复杂度选择检索策略",
    ],
    accent=ORANGE,
    badge="6",
)
pill(550, 900, 130, "直接检索", CYAN)
pill(693, 900, 112, "HyDE", BLUE)
pill(818, 900, 120, "子查询", PURPLE)
pill(550, 944, 130, "回溯问题", ORANGE)
pill(693, 944, 245, "分类过滤", GREEN)
box(
    1040,
    678,
    520,
    330,
    "混合检索 + 重排序",
    [
        "BGE-M3：Dense + Sparse 向量",
        "Milvus WeightedRanker 混合召回",
        "分类 + 生效版本过滤 → 精排",
        "子块召回 → 父块上下文",
        "保留文档、章节、版本、页码",
    ],
    accent=PURPLE,
    badge="7",
)
box(
    1590,
    678,
    285,
    330,
    "证据闸门",
    [
        "结果是否非空",
        "最高分是否达标",
        "分类 / 版本是否冲突",
        "订单字段是否完整",
        "不足 → 澄清或转人工",
    ],
    accent=RED,
    title_size=17,
    detail_size=12,
    badge="8",
)
box(
    1905,
    678,
    615,
    330,
    "上下文组装与受控生成",
    [
        "Prompt = 历史 + 分类 + 订单事实 + 检索上下文",
        "DashScope OpenAI 兼容接口，流式生成",
        "只依据已知事实回答，禁止编造承诺",
        "生成后检查引用一致性与承诺风险",
        "输出答案 + 引用 + 置信信息 + 转接原因",
    ],
    accent=GREEN,
    title_size=17,
    detail_size=12,
    badge="9",
)
# Router fan-out
arrow([(2045, 562), (2045, 615), (280, 615), (280, 678)], BLUE, label="订单存在")
arrow([(2045, 615), (765, 615), (765, 678)], BLUE, label="按意图分流", label_pos=0.55)
arrow([(2045, 615), (2200, 615), (2200, 678)], GREEN, label="通用直答")
arrow(
    [(280, 1008), (280, 1040), (2200, 1040), (2200, 1008)],
    PURPLE,
    dashed=True,
    width=2.2,
    label="订单事实",
)
arrow([(1005, 843), (1040, 843)], BLUE)
arrow([(1560, 843), (1590, 843)], RED)
arrow([(1875, 843), (1905, 843)], GREEN)
arrow(
    [
        (2200, 678),
        (2200, 615),
        (2370, 615),
        (2370, 298),
    ],
    GREEN,
    width=2.8,
    label="生成完成",
)

# 04 Data and platform
panel(40, 1090, 2520, 220, BLUE, "04", "数据与平台层", "业务事实 · 检索索引 · 外部模型")
box(
    70,
    1138,
    670,
    138,
    "MySQL",
    ["售后 FAQ · 模拟订单 · 会话状态 · 转人工记录", "业务事实、上下文与审计信息"],
    accent=CYAN,
    fill="#F4FBFD",
)
box(
    770,
    1138,
    360,
    138,
    "Redis",
    ["FAQ 答案缓存", "BM25 语料缓存"],
    accent=RED,
    fill="#FFF7F7",
)
box(
    1160,
    1138,
    530,
    138,
    "Milvus",
    ["aftersales_kb_v1", "父子块向量 + 来源 / 版本元数据"],
    accent=PURPLE,
    fill="#F8F5FF",
)
box(
    1720,
    1138,
    420,
    138,
    "DashScope / Qwen",
    ["检索策略改写", "受控答案生成"],
    accent=GREEN,
    fill="#F4FCF9",
)
box(
    2170,
    1138,
    350,
    138,
    "可观测性",
    ["结构化日志 · 健康检查", "转接记录 · 处理耗时"],
    accent=SLATE,
    fill="#F8FAFC",
)
arrow([(280, 1008), (280, 1138)], CYAN, dashed=True, width=2.2)
arrow([(775, 1008), (950, 1138)], RED, dashed=True, width=2.2)
arrow([(1300, 1008), (1425, 1138)], PURPLE, dashed=True, width=2.2)
arrow([(2200, 1008), (1930, 1138)], GREEN, dashed=True, width=2.2)

# 05 Offline pipeline
panel(40, 1338, 2520, 220, ORANGE, "05", "知识入库与质量评估", "离线构建，不阻塞在线请求")
box(
    70,
    1388,
    300,
    128,
    "售后知识源",
    ["政策 / 物流 / 保修", "产品手册 / FAQ"],
    accent=ORANGE,
    fill="#FFFAF1",
    detail_size=12,
)
box(
    410,
    1388,
    300,
    128,
    "解析与清洗",
    ["PDF / DOCX / PPT", "图片与扫描件 OCR"],
    accent=ORANGE,
    fill="#FFFAF1",
    detail_size=12,
)
box(
    750,
    1388,
    360,
    128,
    "父子块 + 元数据",
    ["子块召回 · 父块补全", "分类 / 章节 / 版本 / 日期"],
    accent=ORANGE,
    fill="#FFFAF1",
    detail_size=12,
)
box(
    1150,
    1388,
    310,
    128,
    "向量化与入库",
    ["BGE-M3 稠密 + 稀疏", "写入 Milvus"],
    accent=ORANGE,
    fill="#FFFAF1",
    detail_size=12,
)
box(
    1500,
    1388,
    410,
    128,
    "20 条业务评测集",
    ["FAQ / 政策 / 组合 / 订单 / 多轮 / 转接", "标准答案 + 期望引用"],
    accent=SLATE,
    fill="#F8FAFC",
    detail_size=12,
)
box(
    1950,
    1388,
    440,
    128,
    "RAGAS + 人工复核",
    ["Recall@K · 答案正确 · 引用准确", "转人工准确率 · 首 token 延迟"],
    accent=SLATE,
    fill="#F8FAFC",
    detail_size=12,
)
arrow([(370, 1452), (410, 1452)], ORANGE, width=2.2)
arrow([(710, 1452), (750, 1452)], ORANGE, width=2.2)
arrow([(1110, 1452), (1150, 1452)], ORANGE, width=2.2)
arrow([(1460, 1452), (1500, 1452)], SLATE, width=2.2)
arrow([(1910, 1452), (1950, 1452)], SLATE, width=2.2)
arrow(
    [(1310, 1388), (1310, 1276)],
    PURPLE,
    dashed=True,
    width=2.2,
    label="知识索引",
)
arrow(
    [(2170, 1388), (2170, 1276)],
    SLATE,
    dashed=True,
    width=2.2,
    label="质量指标",
)

# Footer
ax.text(
    80,
    1580,
    "设计原则：FAQ 先行 · 动态订单事实与静态知识分离 · 生成前证据闸门 · 会话状态可恢复 · 答案可追溯",
    ha="left",
    va="center",
    fontsize=12.5,
    color=MUTED,
)
ax.text(
    2510,
    1580,
    "v1.1 · 2026-11-05",
    ha="right",
    va="center",
    fontsize=11.5,
    color=SLATE,
)

png_path = OUT_DIR / "smart_aftersales_architecture.png"
svg_path = OUT_DIR / "smart_aftersales_architecture.svg"
fig.savefig(png_path, dpi=120, facecolor=BG, bbox_inches="tight", pad_inches=0.12)
fig.savefig(svg_path, facecolor=BG, bbox_inches="tight", pad_inches=0.12)
plt.close(fig)

print(png_path)
print(svg_path)
