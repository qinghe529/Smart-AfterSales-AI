"""Render the six-step after-sales request flow as PNG and editable SVG."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch


ROOT = Path(__file__).resolve().parent
OUT_DIR = ROOT / "architecture"
OUT_DIR.mkdir(parents=True, exist_ok=True)

BG = "#F3F6FB"
INK = "#17233D"
MUTED = "#5F6D85"
BORDER = "#D9E2F0"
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

fig = plt.figure(figsize=(26, 13.6), dpi=120, facecolor=BG)
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, 2600)
ax.set_ylim(1360, 0)
ax.axis("off")


def rounded(x, y, w, h, face=WHITE, edge=BORDER, radius=18, lw=1.4, z=2):
    patch = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle=f"round,pad=0,rounding_size={radius}",
        linewidth=lw,
        edgecolor=edge,
        facecolor=face,
        zorder=z,
    )
    ax.add_patch(patch)
    return patch


def text(x, y, value, size=13, color=MUTED, weight="normal", ha="left", va="top"):
    ax.text(
        x,
        y,
        value,
        fontsize=size,
        color=color,
        weight=weight,
        ha=ha,
        va=va,
        linespacing=1.35,
        zorder=8,
    )


def arrow(x1, y1, x2, y2, color=BLUE, width=3, dashed=False, label=None):
    ax.annotate(
        "",
        xy=(x2, y2),
        xytext=(x1, y1),
        arrowprops=dict(
            arrowstyle="-|>",
            color=color,
            lw=width,
            linestyle=(0, (7, 5)) if dashed else "solid",
            shrinkA=0,
            shrinkB=0,
            mutation_scale=20,
        ),
        zorder=3,
    )
    if label:
        mx = (x1 + x2) / 2
        my = (y1 + y2) / 2
        ax.text(
            mx,
            my,
            label,
            fontsize=11,
            color=color,
            weight="bold",
            ha="center",
            va="center",
            bbox=dict(boxstyle="round,pad=0.35", fc=BG, ec="none", alpha=0.98),
            zorder=9,
        )


def pill(x, y, w, value, color):
    rounded(x, y, w, 34, face=color + "12", edge=color, radius=16, lw=1.2, z=6)
    text(x + w / 2, y + 17, value, size=11.5, color=color, weight="bold", ha="center", va="center")


def step_block(index, y, title, description, color):
    rounded(75, y, 255, 118, face=color + "0D", edge=color, radius=24, lw=2.0, z=4)
    rounded(96, y + 22, 56, 56, face=color, edge=color, radius=16, lw=0, z=5)
    text(124, y + 50, str(index), size=23, color=WHITE, weight="bold", ha="center", va="center")
    text(168, y + 44, title, size=20, color=INK, weight="bold", va="center")
    text(168, y + 75, description, size=11.5, color=MUTED, va="center")


def detail_block(y, title, lines, color=BLUE):
    rounded(370, y, 1040, 118, face=WHITE, edge=BORDER, radius=20, lw=1.3, z=3)
    rounded(370, y, 8, 118, face=color, edge=color, radius=4, lw=0, z=5)
    text(400, y + 27, title, size=17, color=INK, weight="bold", va="center")
    text(400, y + 55, lines, size=13, color=MUTED, va="top")


def branch_block(y, title, lines, color, height=118):
    rounded(1470, y, 1050, height, face=color + "0B", edge=color, radius=20, lw=1.4, z=3)
    text(1498, y + 27, title, size=16, color=color, weight="bold", va="center")
    text(1498, y + 55, lines, size=12.5, color=MUTED, va="top")


# Header
rounded(42, 28, 2516, 112, face="#EAF1FF", edge="#EAF1FF", radius=24, lw=0, z=0)
rounded(42, 28, 12, 112, face=BLUE, edge=BLUE, radius=6, lw=0, z=1)
text(78, 57, "Smart AfterSales AI", size=32, color=INK, weight="bold", va="center")
text(
    80,
    96,
    "一次用户请求的 6 步主流程  ·  先短路径，后复杂路径",
    size=15,
    color=MUTED,
    va="center",
)
text(2510, 67, "主流程说明 v1.1", size=13, color=SLATE, ha="right", va="center")

# Column labels
text(104, 167, "STEP", size=11.5, color=SLATE, weight="bold", va="center")
text(390, 167, "系统内部发生了什么", size=11.5, color=SLATE, weight="bold", va="center")
text(1492, 167, "关键分支 / 判断", size=11.5, color=SLATE, weight="bold", va="center")

# Step 1
y1 = 195
step_block(1, y1, "接收问题", "用户与接入", BLUE)
detail_block(
    y1,
    "FastAPI 接收并准备上下文",
    "校验会话和业务分类  ·  加载最近 5 轮历史  ·  统一使用 REST / WebSocket",
    BLUE,
)
branch_block(
    y1,
    "输入",
    "用户问题 = 售后意图 + 业务分类 + 可选订单号\n示例：耳机用了 10 天还能退吗？",
    BLUE,
)

# Step 2
y2 = 350
arrow(202, y1 + 118, 202, y2, BLUE)
step_block(2, y2, "FAQ 优先", "最低成本路径", GREEN)
detail_block(
    y2,
    "Redis → BM25 / jieba → MySQL FAQ",
    "先查缓存，再用 BM25 计算相似度；得分达到阈值后读取标准答案",
    GREEN,
)
branch_block(
    y2,
    "命中：立即结束",
    "直接返回标准答案并写入会话历史\n未命中：进入下一步，不调用 RAG",
    GREEN,
)
arrow(1410, y2 + 59, 1470, y2 + 59, GREEN, width=2.4)

# Step 3
y3 = 505
arrow(202, y2 + 118, 202, y3, BLUE)
step_block(3, y3, "识别与路由", "决定是否检索", ORANGE)
detail_block(
    y3,
    "意图分类 + 会话状态 + 订单槽位识别",
    "通用问题直答；售后专业问题准备 RAG；缺订单号或多笔订单时先澄清",
    ORANGE,
)
branch_block(
    y3,
    "两条业务分支",
    "通用问题：直接调用 LLM，不检索企业知识库\n售后专业问题：继续下一步；缺订单号或多订单时先澄清",
    ORANGE,
)
arrow(1410, y3 + 59, 1470, y3 + 59, ORANGE, width=2.4)

# Step 4
y4 = 660
arrow(202, y3 + 118, 202, y4, BLUE)
step_block(4, y4, "取数与校验", "事实 + 依据", PURPLE)
detail_block(
    y4,
    "订单事实查询  ||  售后知识检索  ||  证据闸门",
    "BGE-M3 混合召回 → 分类/生效版本过滤 → 精排 → 父块补全 → 证据是否可靠",
    PURPLE,
)
branch_block(
    y4,
    "订单是可选项",
    "有订单号：读取状态、物流、签收和售后截止时间；无订单号则跳过\n无结果、低分或版本冲突：澄清或转人工",
    PURPLE,
)
arrow(1410, y4 + 59, 1470, y4 + 59, PURPLE, width=2.4)

# Step 5
y5 = 815
arrow(202, y4 + 118, 202, y5, BLUE)
step_block(5, y5, "组装与生成", "受控回答", CYAN)
detail_block(
    y5,
    "证据通过后：历史 + 订单事实 + 政策上下文 → Prompt",
    "通过 DashScope OpenAI 兼容接口调用 Qwen，流式生成答案",
    CYAN,
)
branch_block(
    y5,
    "生成边界",
    "只依据已知事实回答；禁止编造物流节点、退款到账时间或赔偿承诺",
    CYAN,
)
arrow(1410, y5 + 59, 1470, y5 + 59, CYAN, width=2.4)

# Step 6
y6 = 970
arrow(202, y5 + 118, 202, y6, BLUE)
step_block(6, y6, "返回与兜底", "可追溯 + 可转接", RED)
detail_block(
    y6,
    "答案 + 引用 + 置信信息 + 转接建议",
    "WebSocket 推送 start / token / end  ·  保存会话、来源和转人工状态",
    RED,
)
branch_block(
    y6,
    "不能确定时安全兜底",
    "无可靠依据、依据冲突、订单异常、投诉或低置信：建议转人工，不强行生成",
    RED,
)
arrow(1410, y6 + 59, 1470, y6 + 59, RED, width=2.4)

# FAQ shortcut
arrow(
    1240,
    y2,
    1240,
    126,
    GREEN,
    width=3.2,
    dashed=True,
    label="FAQ 命中后短路返回",
)
pill(1110, 93, 310, "不需要 RAG / 不调用大模型", GREEN)

# Bottom key
rounded(72, 1142, 2450, 128, face="#FFFFFF", edge=BORDER, radius=22, lw=1.4, z=2)
text(104, 1173, "只记这一句", size=18, color=INK, weight="bold", va="center")
text(
    104,
    1210,
    "FAQ 能答就不检索；需要专业售后知识才走 RAG；订单是动态事实；知识依据不足就转人工。",
    size=15,
    color=MUTED,
    va="center",
)
rounded(1770, 1170, 710, 72, face="#F8F5FF", edge=PURPLE, radius=16, lw=1.2, z=3)
text(1798, 1192, "离线准备（不属于每次请求）", size=12, color=PURPLE, weight="bold")
text(
    1798,
    1220,
    "售后文档 → 解析/OCR → 父子块 → BGE-M3 → Milvus",
    size=11.5,
    color=MUTED,
)
text(
    74,
    1324,
    "判断顺序：FAQ 先行 → 恢复会话状态 → 按需查订单 / 检索 → 生成前证据闸门 → 无把握转人工",
    size=13,
    color=SLATE,
    va="center",
)

# Footer
text(2510, 1324, "Smart AfterSales AI  ·  2026-11-05", size=11, color=SLATE, ha="right", va="center")

png_path = OUT_DIR / "smart_aftersales_main_flow.png"
svg_path = OUT_DIR / "smart_aftersales_main_flow.svg"
fig.savefig(png_path, dpi=120, facecolor=BG, bbox_inches="tight", pad_inches=0.12)
fig.savefig(svg_path, facecolor=BG, bbox_inches="tight", pad_inches=0.12)
plt.close(fig)

print(png_path)
print(svg_path)
