# -*- coding: utf-8 -*-
"""LLMOptimizers 知识库配图生成器(确定性代码,可复算)。

运行: python scripts/gen-llmoptimizers-figures.py
输出: content/LLMOptimizers/**/images/*.png

图中数值分三类并在图注里区分: 实测/论文数字重绘、教学示意(标注)、手算示例。
"""
import os
import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle

ROOT = os.path.join(os.path.dirname(__file__), "..", "content", "LLMOptimizers")

# ---- 全局风格: 白底、克制配色、中文可读 ----
plt.rcParams.update({
    "font.family": ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "sans-serif"],
    "axes.unicode_minus": False,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "axes.edgecolor": "#444444",
    "axes.grid": True,
    "grid.color": "#e5e5e5",
    "grid.linewidth": 0.6,
    "font.size": 10.5,
    "axes.titlesize": 12,
    "axes.titleweight": "bold",
    "figure.dpi": 170,
    "savefig.bbox": "tight",
})
C = {"blue": "#2563eb", "red": "#dc2626", "green": "#059669",
     "amber": "#d97706", "purple": "#7c3aed", "gray": "#6b7280", "teal": "#0d9488"}


def out(rel):
    p = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    return p


def save(fig, rel):
    fig.savefig(out(rel))
    plt.close(fig)
    print("wrote", rel)


def box(ax, xy, w, h, text, fc="#eff6ff", ec="#3b82f6", fs=9.5, tc="#111111"):
    ax.add_patch(FancyBboxPatch(xy, w, h, boxstyle="round,pad=0.06",
                                fc=fc, ec=ec, lw=1.4))
    ax.text(xy[0] + w / 2, xy[1] + h / 2, text, ha="center", va="center",
            fontsize=fs, color=tc)


def arrow(ax, p0, p1, color="#374151", style="-|>", lw=1.6, ls="-"):
    ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle=style, mutation_scale=14,
                                 color=color, lw=lw, linestyle=ls))


def clean_ax(ax, xlim, ylim):
    ax.set_xlim(*xlim); ax.set_ylim(*ylim)
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.grid(False)


# ============ F0 时间线 (_garden) ============
def fig_timeline():
    events = [
        (1951, "Robbins-Monro\n随机逼近", C["gray"], -1),
        (1964, "Polyak\n动量法", C["gray"], 1),
        (1983, "Nesterov\n加速", C["gray"], -1),
        (2011, "AdaGrad", C["blue"], 1),
        (2012, "RMSProp", C["blue"], -1),
        (2014.9, "Adam", C["blue"], 1),
        (2017.9, "AdamW", C["blue"], -1),
        (2018, "AMSGrad /\nAdafactor / Shampoo", C["teal"], 1),
        (2021, "8-bit\n优化器", C["teal"], -1),
        (2022, "muP /\nmuTransfer", C["amber"], 1),
        (2023, "Lion / Sophia", C["amber"], -1),
        (2024, "Schedule-Free\nSOAP / Muon", C["red"], 1),
        (2025, "Moonlight /\nK2 MuonClip", C["red"], -1),
        (2026, "变体与基准\n重估", C["purple"], 1),
    ]
    fig, ax = plt.subplots(figsize=(12, 3.6))
    x0, x1 = 1949, 2028.5
    ax.axhline(0, color="#9ca3af", lw=2, zorder=1)
    for yr, label, color, side in events:
        ax.scatter([yr], [0], s=42, color=color, zorder=3)
        ax.annotate(label, (yr, 0), xytext=(yr, side * 0.55),
                    ha="center", va="center", fontsize=8.6, color="#111111",
                    arrowprops=dict(arrowstyle="-", color=color, lw=1.0))
    for yr in range(1950, 2030, 10):
        ax.text(yr, -0.12, str(yr), ha="center", va="top", fontsize=8, color="#6b7280")
    clean_ax(ax, (x0, x1), (-1.15, 1.15))
    ax.set_title("优化器七十五年: 从随机逼近到矩阵正交化")
    save(fig, "_garden/images/fig-timeline.png")


# ============ 1.1.1 SGD ============
def fig_gd_vs_sgd():
    rng = np.random.default_rng(0)
    A = np.array([[1.0, 0.0], [0.0, 0.12]])

    def grad(w, noise=0.0):
        return A @ w + rng.normal(0, noise, 2)

    def run(noise, lr=0.55, steps=60):
        w = np.array([1.35, 1.15])
        path = [w.copy()]
        for _ in range(steps):
            w = w - lr * grad(w, noise)
            path.append(w.copy())
        return np.array(path)

    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.2), sharex=True, sharey=True)
    gx = np.linspace(-1.6, 1.6, 200)
    gy = np.linspace(-1.4, 1.4, 200)
    X, Y = np.meshgrid(gx, gy)
    Z = 0.5 * (X ** 2 + 0.12 * Y ** 2)
    for ax, noise, name in [(axes[0], 0.0, "全量梯度下降 (GD): 无噪声"),
                            (axes[1], 0.10, "随机梯度下降 (SGD): 小批量噪声")]:
        ax.contour(X, Y, Z, levels=12, colors="#d1d5db", linewidths=0.8)
        p = run(noise)
        ax.plot(p[:, 0], p[:, 1], "-o", color=C["blue"], ms=2.6, lw=1.4)
        ax.plot(*p[0], "s", color=C["red"], ms=7)
        ax.set_title(name)
        ax.set_xlabel("$w_1$"); ax.set_ylabel("$w_2$")
    save(fig, "1-经典基石/1.1-梯度下降家族/images/fig-gd-vs-sgd.png")


# ============ 1.1.2 动量 ============
def fig_momentum():
    a, b = 1.0, 30.0  # 峡谷: y 方向曲率大

    def grad(w):
        return np.array([a * w[0], b * w[1]])

    def run(kind, lr, beta=0.9, steps=80):
        w = np.array([1.0, 0.42]); v = np.zeros(2); path = [w.copy()]
        for _ in range(steps):
            g = grad(w)
            if kind == "gd":
                w = w - lr * g
            elif kind == "momentum":
                v = beta * v + g
                w = w - lr * v
            else:  # nesterov: 先走半步动量再算梯度
                w_ahead = w - lr * beta * v
                v = beta * v + grad(w_ahead)
                w = w - lr * v
            path.append(w.copy())
        return np.array(path)

    gx = np.linspace(-1.2, 1.2, 220); gy = np.linspace(-0.55, 0.6, 220)
    X, Y = np.meshgrid(gx, gy); Z = 0.5 * (a * X ** 2 + b * Y ** 2)
    fig, ax = plt.subplots(figsize=(8.6, 4.6))
    ax.contour(X, Y, Z, levels=16, colors="#d1d5db", linewidths=0.8)
    for kind, lr, color, name in [("gd", 0.055, C["gray"], "GD (lr=0.055): 来回震荡"),
                                  ("momentum", 0.012, C["blue"], "动量 β=0.9: 抑制震荡"),
                                  ("nesterov", 0.012, C["red"], "Nesterov: 先预判再修正")]:
        p = run(kind, lr)
        ax.plot(p[:, 0], p[:, 1], "-", color=color, lw=1.8, label=name)
        ax.plot(*p[0], "s", color=color, ms=6)
    ax.legend(fontsize=9, loc="upper left")
    ax.set_xlabel("$w_1$ (平缓方向)"); ax.set_ylabel("$w_2$ (陡峭方向)")
    ax.set_title("狭长谷底上的三种走法(曲率比 1:30)")
    save(fig, "1-经典基石/1.1-梯度下降家族/images/fig-momentum-ravine.png")


# ============ 1.2.1 AdaGrad / RMSProp ============
def fig_adagrad_rmsprop():
    rng = np.random.default_rng(3)
    steps = 4000
    g2 = rng.normal(0.35, 0.22, steps) ** 2 + 0.02  # 某坐标平方梯度序列
    G = np.cumsum(g2)
    ema = np.zeros(steps); beta = 0.99
    for t in range(1, steps):
        ema[t] = beta * ema[t - 1] + (1 - beta) * g2[t]
    lr0 = 0.1
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.9))
    t = np.arange(1, steps + 1)
    axes[0].plot(t, lr0 / (np.sqrt(G) + 1e-8), color=C["blue"], lw=1.6)
    axes[0].set_title("AdaGrad: 有效步长 $\\eta/\\sqrt{G_t}$")
    axes[0].set_xlabel("步数 t"); axes[0].set_ylabel("有效步长")
    axes[0].set_yscale("log")
    axes[0].annotate("单调下降 → 后期几乎不动", (1400, 0.004), fontsize=9, color=C["red"])
    axes[1].plot(t, lr0 / (np.sqrt(ema) + 1e-8), color=C["green"], lw=1.6)
    axes[1].set_title("RMSProp: 有效步长 $\\eta/\\sqrt{EMA(g^2)}$")
    axes[1].set_xlabel("步数 t")
    axes[1].set_yscale("log")
    axes[1].annotate("EMA 遗忘旧梯度 → 步长稳定", (1400, 0.42), fontsize=9, color=C["green"])
    save(fig, "1-经典基石/1.2-自适应学习率/images/fig-adagrad-rmsprop.png")


# ============ 1.2.2 Adam ============
def fig_adam_anatomy():
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.9))
    t = np.arange(1, 3001)
    axes[0].plot(t, 1 / (1 - 0.9 ** t), color=C["blue"], lw=1.8, label="$\\beta_1=0.9$ (一阶矩)")
    axes[0].plot(t, 1 / (1 - 0.999 ** t), color=C["red"], lw=1.8, label="$\\beta_2=0.999$ (二阶矩)")
    axes[0].axhline(1, color="#9ca3af", lw=1, ls="--")
    axes[0].axhline(1.1, color="#d97706", lw=1, ls=":")
    axes[0].axvline(2397, color="#d97706", lw=1, ls=":")
    axes[0].annotate("2397 步回到 1.1", (1150, 1.35), fontsize=9, color="#d97706")
    axes[0].set_yscale("log")
    axes[0].set_title("偏差修正因子 $1/(1-\\beta^t)$: 长时标衰减")
    axes[0].set_xlabel("步数 t"); axes[0].legend(fontsize=9)
    rng = np.random.default_rng(7)
    n = 40000
    g = rng.normal(0, 1, n) * rng.choice([0.2, 1.0, 3.0], n, p=[0.5, 0.35, 0.15])
    v_ema = np.convolve(g ** 2, np.ones(200) / 200, mode="same") + 1e-8
    adam_upd = np.abs(g) / np.sqrt(v_ema)
    adam_upd = np.clip(adam_upd, 0, 5)
    axes[1].hist(adam_upd, bins=120, density=True, color=C["blue"], alpha=0.75, label="Adam 型 |更新|/lr (示意)")
    axes[1].axvline(1.0, color=C["red"], lw=2.4, label="Lion / sign: 恒等于 1")
    axes[1].set_xlim(0, 4); axes[1].set_xlabel("归一化更新幅度")
    axes[1].set_title("逐坐标更新幅度分布(教学示意)")
    axes[1].legend(fontsize=9)
    save(fig, "1-经典基石/1.2-自适应学习率/images/fig-adam-anatomy.png")


# ============ 1.2.3 AdamW ============
def fig_adamw_flow():
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.0))
    for ax in axes:
        clean_ax(ax, (0, 10), (0, 6))
    ax = axes[0]
    ax.set_title("Adam + L2: 衰减被自适应步长缩放")
    box(ax, (0.3, 4.6), 4.2, 1.0, "损失 + $\\lambda\\|\\theta\\|^2$ 一起进梯度", "#fef2f2", C["red"])
    box(ax, (5.3, 4.6), 4.2, 1.0, "梯度进 $m_t, v_t$", "#eff6ff", C["blue"])
    box(ax, (2.6, 2.5), 5.2, 1.1, "更新 $=\\eta\\cdot \\hat m_t/(\\sqrt{\\hat v_t}+\\epsilon)$\n衰减项同样被 $1/\\sqrt{\\hat v_t}$ 除", "#fef2f2", C["red"])
    arrow(ax, (4.5, 4.6), (5.3, 5.1))
    arrow(ax, (7.4, 4.6), (5.6, 3.6))
    ax.text(5, 0.9, "梯度方差大的参数, 权重衰减反而弱 → 正则强度失控", ha="center", fontsize=9.5, color=C["red"])
    ax = axes[1]
    ax.set_title("AdamW: 衰减与自适应更新解耦")
    box(ax, (0.3, 4.6), 4.2, 1.0, "纯损失梯度进 $m_t, v_t$", "#eff6ff", C["blue"])
    box(ax, (5.3, 4.6), 4.2, 1.0, "衰减 $-\\eta\\lambda\\theta$ 单独施加", "#f0fdf4", C["green"])
    box(ax, (2.6, 2.5), 5.2, 1.1, "更新 $=\\eta\\cdot \\hat m_t/(\\sqrt{\\hat v_t}+\\epsilon) - \\eta\\lambda\\theta$\n两项互不干扰", "#f0fdf4", C["green"])
    arrow(ax, (2.4, 4.6), (4.4, 3.6))
    arrow(ax, (7.4, 4.6), (6.0, 3.6))
    ax.text(5, 0.9, "每个参数感受到的正则强度一致, 超参可单独调", ha="center", fontsize=9.5, color=C["green"])
    save(fig, "1-经典基石/1.2-自适应学习率/images/fig-adamw-decoupled.png")


# ============ 1.2.4 收敛与泛化 ============
def fig_amsgrad_flat():
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.9))
    rng = np.random.default_rng(11)
    t = np.arange(1, 500)
    v = 0.02 + np.abs(rng.normal(0, 0.012, 499)).cumprod() ** 0.0 * 0  # placeholder
    v = np.abs(np.convolve(rng.normal(0, 1, 499), np.ones(30) / 30, mode="same")) * 0.05 + 0.01
    vmax = np.maximum.accumulate(v)
    axes[0].plot(t, v, color=C["gray"], lw=1.2, label="$v_t$ (Adam): 可上可下")
    axes[0].plot(t, vmax, color=C["red"], lw=2.0, label="$\\hat v_t = \\max$ 历史 (AMSGrad)")
    axes[0].set_title("AMSGrad: 让有效步长只降不升")
    axes[0].set_xlabel("步数 t"); axes[0].legend(fontsize=9)
    x = np.linspace(-3.2, 3.2, 800)
    def valley(x, c, w, d):
        return -d * np.exp(-((x - c) / w) ** 2)
    train = 2.0 + valley(x, -1.2, 0.28, 2.2) + valley(x, 1.4, 1.05, 1.9) + 0.02 * x ** 2
    test = train + 0.18 * np.exp(-((x + 1.2) / 0.5) ** 2) + 0.05
    axes[1].plot(x, train, color=C["blue"], lw=1.8, label="训练损失面(示意)")
    axes[1].plot(x, test, color=C["red"], lw=1.8, ls="--", label="测试损失面(示意)")
    axes[1].annotate("尖锐极小:\n训练好, 测试差", (-1.2, 0.6), ha="center", fontsize=9, color=C["red"])
    axes[1].annotate("平坦极小:\n两面都低", (1.4, 0.55), ha="center", fontsize=9, color=C["green"])
    axes[1].set_title("Wilson et al. 2017 的图景: 锐利 vs 平坦")
    axes[1].set_xlabel("参数方向(一维切片)")
    axes[1].legend(fontsize=9)
    save(fig, "1-经典基石/1.2-自适应学习率/images/fig-amsgrad-flatminima.png")


# ============ 2.1.1 显存核算 ============
def fig_memory():
    comps = ["参数\n(bf16)", "梯度\n(bf16)", "fp32\n主权重", "动量\n(fp32)", "二阶矩\n(fp32)"]
    data = {
        "SGD+动量": [2, 2, 4, 4, 0],
        "AdamW": [2, 2, 4, 4, 4],
        "8-bit Adam": [2, 2, 4, 1, 1],
        "Lion / Muon": [2, 2, 4, 4, 0],
        "Adafactor(无动量)": [2, 2, 4, 0, 0.2],
    }
    colors = ["#93c5fd", "#bfdbfe", "#fca5a5", "#fdba74", "#f87171"]
    fig, ax = plt.subplots(figsize=(9.6, 4.6))
    x = np.arange(len(data))
    bottom = np.zeros(len(data))
    for i, comp in enumerate(comps):
        vals = np.array([v[i] for v in data.values()], dtype=float)
        ax.bar(x, vals, bottom=bottom, color=colors[i], label=comp, width=0.62,
               edgecolor="white")
        bottom += vals
    for xi, (name, vals) in zip(x, data.items()):
        total = sum(vals)
        gb7 = total * 7e9 / 1e9
        ax.text(xi, total + 0.5, f"{total:.0f} B\n7B≈{gb7:.0f} GB", ha="center", fontsize=9, fontweight="bold")
    ax.set_xticks(x); ax.set_xticklabels(data.keys(), fontsize=9.5)
    ax.set_ylabel("每参数字节数 (byte/param)")
    ax.set_title("混合精度训练下每参数内存构成(口径: bf16 参数+梯度, fp32 主权重与状态)")
    ax.legend(fontsize=8.6, ncol=5, loc="upper left", bbox_to_anchor=(0, -0.12))
    ax.set_ylim(0, 24)
    save(fig, "2-大模型训练的约束/2.1-显存与状态开销/images/fig-memory-breakdown.png")


# ============ 2.1.2 8-bit ============
def fig_blockwise():
    fig, ax = plt.subplots(figsize=(10.5, 3.4))
    clean_ax(ax, (0, 24), (0, 6))
    vals = np.random.default_rng(5).normal(0, 1, 96)
    nb, bs = 4, 24
    for b in range(nb):
        blk = vals[b * bs:(b + 1) * bs]
        c = np.max(np.abs(blk))
        x0 = 1 + b * 5.5
        ax.add_patch(Rectangle((x0, 2.2), 4.6, 1.6, fc="#eff6ff", ec=C["blue"], lw=1.4))
        ax.text(x0 + 2.3, 3.0, f"块 {b+1}: 量化值 = 状态 / $c_{b+1}$\n$c_{b+1}$=max|块内|={c:.2f}",
                ha="center", va="center", fontsize=8.8)
        if b < nb - 1:
            arrow(ax, (x0 + 4.7, 3.0), (x0 + 5.4, 3.0))
    ax.text(12, 1.2, "每块一个 fp32 缩放常数 $c_i$; 块内 8-bit 存储; 反量化时乘回 $c_i$ → 块界让离群值不污染全张量",
            ha="center", fontsize=9.5)
    ax.text(12, 5.0, "8-bit 优化器的 block-wise 量化(Dettmers et al. 2022)", ha="center", fontsize=12, fontweight="bold")
    save(fig, "2-大模型训练的约束/2.1-显存与状态开销/images/fig-blockwise-quant.png")


# ============ 2.2.1 损失尖峰 ============
def fig_loss_spike():
    rng = np.random.default_rng(9)
    t = np.arange(0, 100000, 100)
    base = 6.0 * np.exp(-t / 26000) + 2.05 + rng.normal(0, 0.012, len(t))
    spike_at = np.argmin(np.abs(t - 61000))
    recovered = base.copy()
    recovered[spike_at:spike_at + 80] += 1.1 * np.exp(-np.arange(80) / 18)
    diverged = base.copy()
    diverged[spike_at:] += np.minimum(5.5, np.exp((t[spike_at:] - 61000) / 9000) * 0.8)
    gradn = np.exp(-t / 30000) * 0.9 + 0.25 + np.abs(rng.normal(0, 0.05, len(t)))
    gradn[spike_at] = 9.5
    fig, axes = plt.subplots(2, 1, figsize=(9.8, 5.6), sharex=True,
                             gridspec_kw={"height_ratios": [2.2, 1]})
    axes[0].plot(t, recovered, color=C["blue"], lw=1.1, label="恢复: 回滚 checkpoint + 跳过坏数据")
    axes[0].plot(t, diverged, color=C["red"], lw=1.1, label="发散: 损失一发不可收拾")
    axes[0].axvline(61000, color="#9ca3af", ls="--", lw=1)
    axes[0].annotate("loss spike", (61000, 7.4), fontsize=10, color=C["red"])
    axes[0].set_ylabel("训练损失"); axes[0].legend(fontsize=9)
    axes[0].set_title("损失尖峰的两种结局(教学示意曲线, 形态参照 PaLM/GLM-130B 报告)")
    axes[1].plot(t, gradn, color=C["gray"], lw=0.9)
    axes[1].set_ylabel("梯度范数"); axes[1].set_xlabel("步数")
    axes[1].annotate("尖峰前梯度范数先异常", (52000, 6.5), fontsize=9, color=C["red"])
    save(fig, "2-大模型训练的约束/2.2-稳定性与日程/images/fig-loss-spike.png")


# ============ 2.2.2 学习率日程 ============
def fig_lr_schedules():
    T = 1000
    t = np.arange(T)
    warm = 30
    def warmup(x, peak):
        return np.minimum(x / warm, 1.0) * peak
    cosine = warmup(t, 1.0) * 0.5 * (1 + np.cos(np.pi * np.clip((t - warm) / (T - warm), 0, 1)))
    linear = warmup(t, 1.0) * np.clip(1 - (t - warm) / (T - warm), 0, 1)
    wsd = warmup(t, 1.0).copy()
    dec = t > 850
    wsd[dec] = 0.5 ** ((t[dec] - 850) / 60.0)
    const = warmup(t, 1.0)
    fig, axes = plt.subplots(1, 2, figsize=(10.8, 3.9))
    axes[0].plot(t, cosine, color=C["blue"], lw=1.8, label="cosine 退火")
    axes[0].plot(t, linear, color=C["green"], lw=1.8, label="线性到零")
    axes[0].plot(t, wsd, color=C["red"], lw=1.8, label="WSD (MiniCPM)")
    axes[0].plot(t, const, color=C["gray"], lw=1.4, ls="--", label="恒定 (warmup 后)")
    axes[0].set_title("四种学习率日程(峰值归一化)")
    axes[0].set_xlabel("步数"); axes[0].set_ylabel("学习率")
    axes[0].legend(fontsize=8.6)
    def loss_curve(lr, final_boost):
        lr_n = lr / lr.max()
        l = 4.6 * np.exp(-np.cumsum(lr_n) / 260) + 1.9
        l += 0.35 * (1 - lr_n) * np.exp(-np.cumsum(lr_n) / 800)
        l -= final_boost * np.clip((t - 850) / 150, 0, 1) * 0.55
        return l
    axes[1].plot(t, loss_curve(cosine, 0.6), color=C["blue"], lw=1.8, label="cosine 对应损失")
    axes[1].plot(t, loss_curve(wsd, 1.05), color=C["red"], lw=1.8, label="WSD 对应损失")
    axes[1].annotate("衰减段损失陡降\n(MiniCPM 报告的现象)", (700, 3.35), fontsize=9, color=C["red"])
    axes[1].set_title("WSD: 平时略高, 退火时追平(示意)")
    axes[1].set_xlabel("步数"); axes[1].set_ylabel("验证损失(示意)")
    axes[1].legend(fontsize=8.6)
    save(fig, "2-大模型训练的约束/2.2-稳定性与日程/images/fig-lr-schedules.png")


# ============ 2.2.3 muP ============
def fig_mup():
    lr = np.logspace(-3.6, -0.6, 90)
    widths = [256, 1024, 4096, 16384]
    fig, axes = plt.subplots(1, 2, figsize=(10.8, 4.0), sharey=True)
    colors = plt.cm.viridis(np.linspace(0.85, 0.15, len(widths)))
    for ax, mode in [(axes[0], "SP"), (axes[1], "muP")]:
        for w, c in zip(widths, colors):
            if mode == "SP":
                opt = 8e-3 * (256 / w) ** 0.9          # 最优 lr 随宽度漂移
                depth = 0.55 - 0.05 * np.log2(w / 256)
            else:
                opt = 8e-3                              # 最优 lr 对齐
                depth = 0.55 - 0.05 * np.log2(w / 256)
            loss = 2.2 + 6.5 * (np.log10(lr / opt)) ** 2 - depth
            loss[loss > 4.6] = np.nan
            ax.plot(lr, loss, color=c, lw=1.9, label=f"宽度 {w}")
        ax.set_xscale("log")
        ax.set_xlabel("学习率")
        ax.set_title("标准参数化 (SP): 最优 lr 随宽度漂移" if mode == "SP" else "muP: 最优 lr 对齐, 宽即更好")
        ax.legend(fontsize=8.4)
    axes[0].set_ylabel("训练损失(教学示意)")
    save(fig, "2-大模型训练的约束/2.2-稳定性与日程/images/fig-mup-transfer.png")


# ============ 3.1.1 Adafactor ============
def fig_adafactor():
    fig, ax = plt.subplots(figsize=(11, 3.6))
    clean_ax(ax, (0, 26), (0, 7))
    rng = np.random.default_rng(4)
    G2 = rng.gamma(1.5, 1.0, (6, 9))
    ax.add_patch(Rectangle((0.5, 0.6), 5.4, 5.2, fc="#fef2f2", ec=C["red"], lw=1.4))
    ax.imshow(G2, extent=(0.9, 5.5, 0.9, 5.5), cmap="Reds", alpha=0.55)
    ax.text(3.2, 6.15, "二阶矩矩阵 $V$ ($m\\times n$)", ha="center", fontsize=10)
    r = G2.mean(1); c = G2.mean(0)
    ax.add_patch(Rectangle((7.6, 0.6), 1.1, 5.2, fc="#eff6ff", ec=C["blue"], lw=1.4))
    ax.text(8.15, 6.15, "行均值 $r$", ha="center", fontsize=10)
    ax.add_patch(Rectangle((10.2, 6.0), 5.4, 1.0, fc="#eff6ff", ec=C["blue"], lw=1.4))
    ax.text(12.9, 7.35, "列均值 $c$", ha="center", fontsize=10)
    ax.text(9.4, 3.2, "+", fontsize=18, ha="center", color="#374151")
    ax.text(17.2, 3.2, "→", fontsize=16, ha="center", color="#374151")
    V = np.outer(r, c) / r.mean()
    ax.add_patch(Rectangle((18.6, 0.6), 5.4, 5.2, fc="#f0fdf4", ec=C["green"], lw=1.4))
    ax.imshow(V, extent=(19.0, 23.6, 0.9, 5.5), cmap="Greens", alpha=0.55)
    ax.text(21.3, 6.15, "$\\hat V = r c^\\top / \\mathrm{mean}(r)$", ha="center", fontsize=10)
    ax.text(13, 0.05, "存储 $m\\times n$ → $m+n$: 4096×4096 的层从 16.7M 个数降到 8192 个", ha="center", fontsize=10, color=C["green"])
    save(fig, "3-省内存与新方向/3.1-分解与符号化/images/fig-adafactor-rank1.png")


# ============ 3.1.2 Lion ============
def fig_lion():
    fig, axes = plt.subplots(1, 2, figsize=(10.6, 3.9))
    ax = axes[0]
    clean_ax(ax, (0, 10), (0, 6))
    box(ax, (0.4, 4.4), 3.0, 1.2, "梯度 $g_t$", "#f9fafb", "#6b7280")
    box(ax, (4.2, 4.4), 5.2, 1.2, "插值 $u_t=\\beta_1 m_{t-1}+(1-\\beta_1)g_t$\n取符号 $\\mathrm{sign}(u_t)$", "#fef2f2", C["red"])
    box(ax, (4.2, 2.2), 5.2, 1.2, "更新参数\n$\\theta \\leftarrow \\theta - \\eta(\\mathrm{sign}(u_t)+\\lambda\\theta)$", "#eff6ff", C["blue"])
    box(ax, (0.4, 2.2), 3.0, 1.2, "EMA 动量\n$m_t=\\beta_2 m_{t-1}+(1-\\beta_2)g_t$", "#f0fdf4", C["green"])
    arrow(ax, (3.4, 5.0), (4.2, 5.0))
    arrow(ax, (6.8, 4.4), (6.8, 3.4))
    arrow(ax, (1.9, 3.4), (1.9, 2.9 + 1.2 - 1.2), color=C["green"])
    ax.text(5, 0.6, "注意顺序: 先用旧动量更新参数, 再把 $g_t$ 并进动量 —— 两个 $\\beta$ 各管一段", ha="center", fontsize=9)
    ax.set_title("Lion 的一步")
    ax = axes[1]
    rng = np.random.default_rng(12)
    upd_adam = np.abs(rng.normal(0, 1, 30000))
    upd_adam /= upd_adam.mean()
    ax.hist(np.clip(upd_adam, 0, 4), bins=100, density=True, alpha=0.7, color=C["blue"], label="Adam: 幅度有分布")
    ax.axvline(1.0, color=C["red"], lw=2.6, label="Lion: 每个坐标恒为 $\\eta$")
    ax.set_xlim(0, 3.5); ax.set_title("逐坐标更新幅度(教学示意)")
    ax.set_xlabel("更新幅度 / 平均幅度"); ax.legend(fontsize=9)
    save(fig, "3-省内存与新方向/3.1-分解与符号化/images/fig-lion-sign.png")


# ============ 3.1.3 Sophia ============
def fig_sophia():
    fig, ax = plt.subplots(figsize=(11, 4.4))
    clean_ax(ax, (0, 24), (0, 9))
    box(ax, (0.5, 6.8), 5.2, 1.4, "每步: 梯度 $g_t$", "#f9fafb", "#6b7280")
    box(ax, (7.0, 6.8), 6.6, 1.4, "动量 $m_t=\\beta_1 m_{t-1}+(1-\\beta_1)g_t$", "#eff6ff", C["blue"])
    box(ax, (15.0, 6.8), 8.4, 1.4, "每 $k=10$ 步: Hutchinson 估计对角 Hessian\n$\\hat h = u\\odot (H u)$, $u\\sim N(0,I)$; 并入 EMA $h_t$", "#fef2f2", C["red"], fs=8.8)
    box(ax, (4.0, 3.4), 7.6, 1.5, "预条件更新 $m_t/(h_t+\\epsilon)$", "#eff6ff", C["blue"])
    box(ax, (13.2, 3.4), 7.6, 1.5, "逐元素裁剪到 $[-\\rho,\\rho]$\n控住最坏情况更新", "#f0fdf4", C["green"])
    arrow(ax, (5.7, 7.5), (7.0, 7.5))
    arrow(ax, (13.6, 7.5), (15.0, 7.5))
    arrow(ax, (10.3, 6.8), (7.6, 4.9))
    arrow(ax, (19.2, 6.8), (17.0, 4.9))
    arrow(ax, (11.6, 4.15), (13.2, 4.15))
    ax.text(12, 1.9, "曲率大的坐标步长小, 曲率小的步长大; 裁剪挡住非凸区域的坏曲率估计", ha="center", fontsize=9.5)
    ax.text(12, 0.7, "均摊开销约 5%: 十步才估一次 Hessian 对角, 其余步只做 EMA 与除法", ha="center", fontsize=9.5, color=C["gray"])
    ax.set_title("Sophia: 轻量二阶预条件 + 逐元素裁剪")
    save(fig, "3-省内存与新方向/3.1-分解与符号化/images/fig-sophia-flow.png")


# ============ 4.1.1 KFAC ============
def fig_kfac():
    fig, ax = plt.subplots(figsize=(11, 4.2))
    clean_ax(ax, (0, 26), (0, 8))
    ax.add_patch(Rectangle((0.5, 1.0), 6.2, 6.2, fc="#f9fafb", ec="#9ca3af", lw=1.3))
    for i in range(3):
        ax.add_patch(Rectangle((0.9 + i * 1.9, 5.0 - i * 1.9), 1.5, 1.5, fc="#fee2e2", ec=C["red"], lw=1.2))
    ax.text(3.6, 0.4, "全量 Fisher: 巨大, 不可存", ha="center", fontsize=9.5)
    ax.text(7.6, 4.2, "→", fontsize=16)
    ax.add_patch(Rectangle((8.6, 1.0), 6.2, 6.2, fc="#f9fafb", ec="#9ca3af", lw=1.3))
    for i in range(3):
        ax.add_patch(Rectangle((9.0 + i * 1.9, 5.0 - i * 1.9), 1.5, 1.5, fc="#dbeafe", ec=C["blue"], lw=1.6))
    ax.text(11.7, 0.4, "按层块对角近似", ha="center", fontsize=9.5)
    ax.text(15.7, 4.2, "→", fontsize=16)
    box(ax, (16.6, 4.6), 4.0, 2.2, "层内再分解:\n$F_l \\approx A\\otimes B$\n$A=E[aa^\\top]$, $B=E[gg^\\top]$", "#eff6ff", C["blue"], fs=8.8)
    box(ax, (21.4, 4.6), 4.2, 2.2, "求逆也分解:\n$F_l^{-1}g \\approx A^{-1}gB^{-1}$\n只逆两个小矩阵", "#f0fdf4", C["green"], fs=8.8)
    ax.text(21.0, 2.6, "$a$: 层输入激活;  $g$: 对层输出的梯度", ha="center", fontsize=9)
    ax.text(13, 7.6, "K-FAC 的两级近似", ha="center", fontsize=12, fontweight="bold")
    save(fig, "4-二阶曲率路线/4.1-从KFAC到SOAP/images/fig-kfac.png")


# ============ 4.1.2 Shampoo / SOAP ============
def fig_shampoo_soap():
    fig, axes = plt.subplots(1, 2, figsize=(11.6, 4.6))
    ax = axes[0]; clean_ax(ax, (0, 10), (0, 9))
    box(ax, (0.4, 6.9), 4.4, 1.4, "梯度矩阵 $G_t$ ($m\\times n$)", "#f9fafb", "#6b7280")
    box(ax, (0.4, 4.7), 4.4, 1.5, "$L {+}= G_tG_t^\\top$ ($m\\times m$)\n$R {+}= G_t^\\top G_t$ ($n\\times n$)", "#fef2f2", C["red"], fs=9)
    box(ax, (5.4, 4.7), 4.2, 1.5, "各取 $-1/4$ 次幂\n$L^{-1/4}, R^{-1/4}$", "#eff6ff", C["blue"], fs=9)
    box(ax, (2.6, 2.1), 5.2, 1.4, "更新: $W \\leftarrow W - \\eta\\, L^{-1/4} G_t R^{-1/4}$", "#f0fdf4", C["green"], fs=9)
    arrow(ax, (2.6, 6.9), (2.6, 6.2))
    arrow(ax, (4.8, 5.45), (5.4, 5.45))
    arrow(ax, (7.5, 4.7), (5.6, 3.5))
    ax.text(5, 0.9, "左右各夹一个预条件子: 矩阵版全量 AdaGrad", ha="center", fontsize=9.3)
    ax.set_title("Shampoo (2018)")
    ax = axes[1]; clean_ax(ax, (0, 10), (0, 9))
    box(ax, (0.4, 6.9), 4.6, 1.4, "对 $L, R$ 做特征分解\n$Q_L, Q_R$ (低频更新)", "#fef2f2", C["red"], fs=9)
    box(ax, (5.5, 6.9), 4.2, 1.4, "旋转梯度进特征基\n$\\tilde G = Q_L^\\top G Q_R$", "#eff6ff", C["blue"], fs=9)
    box(ax, (5.5, 4.4), 4.2, 1.5, "在特征基里跑 AdamW\n(逐坐标自适应)", "#f0fdf4", C["green"], fs=9)
    box(ax, (5.5, 2.0), 4.2, 1.3, "旋转回更新\n$W \\leftarrow W - \\eta Q_L \\tilde U Q_R^\\top$", "#f9fafb", "#6b7280", fs=9)
    arrow(ax, (7.6, 6.9), (7.6, 5.9))
    arrow(ax, (7.6, 4.4), (7.6, 3.3))
    ax.text(2.0, 3.2, "特征基\n缓变", ha="center", fontsize=9.3, color=C["red"])
    arrow(ax, (5.1, 7.6), (5.5, 7.6), color=C["red"])
    ax.text(5, 0.7, "基变缓 → 分解可以很久做一次; 逐坐标自适应交给 Adam", ha="center", fontsize=9.3)
    ax.set_title("SOAP (2024)")
    save(fig, "4-二阶曲率路线/4.1-从KFAC到SOAP/images/fig-shampoo-soap.png")


# ============ 5.1.1 Newton-Schulz + Muon 流程 ============
def fig_newton_schulz():
    rng = np.random.default_rng(42)
    X = rng.normal(0, 1, (10, 10))
    X = X / np.linalg.norm(X, 2) * 0.9
    a, b, c = 3.4445, -4.7750, 2.0315
    sigs = [np.linalg.svd(X, compute_uv=False)]
    for _ in range(5):
        X = a * X + b * (X @ X.T) @ X + c * (X @ X.T @ X.T) @ (X @ X.T) @ X if False else a * X + b * X @ (X.T @ X) + c * X @ (X.T @ X) @ (X.T @ X)
        sigs.append(np.linalg.svd(X, compute_uv=False))
    sigs = np.array(sigs)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.0))
    for i in range(sigs.shape[1]):
        axes[0].plot(range(6), sigs[:, i], "-o", ms=3.5, color=C["blue"], alpha=0.65)
    axes[0].axhline(1, color=C["red"], ls="--", lw=1.4)
    axes[0].set_xlabel("Newton-Schulz 迭代步数"); axes[0].set_ylabel("奇异值")
    axes[0].set_title("随机 10×10 矩阵: 5 步后的奇异值分布")
    axes[0].annotate("目标是近似极因子 $UV^\\top$", (2.6, 1.06), fontsize=9.5, color=C["red"])
    x = np.linspace(0, 1.15, 300)
    phi = a * x + b * x ** 3 + c * x ** 5
    axes[1].plot(x, phi, color=C["blue"], lw=2, label="$\\phi(x)=3.4445x-4.7750x^3+2.0315x^5$")
    axes[1].plot(x, x, color="#9ca3af", ls="--", lw=1.2, label="不动点参考 $y=x$")
    axes[1].axhline(1, color=C["red"], ls="--", lw=1)
    axes[1].set_xlabel("输入奇异值"); axes[1].set_ylabel("输出奇异值")
    axes[1].set_title("Muon 五次多项式的奇异值响应(非精确极分解)")
    axes[1].legend(fontsize=8.6, loc="upper left")
    save(fig, "5-Muon与矩阵正交化/5.1-Muon机制/images/fig-newton-schulz.png")


def fig_muon_pipeline():
    fig, ax = plt.subplots(figsize=(11.6, 4.4))
    clean_ax(ax, (0, 26), (0, 9))
    box(ax, (0.5, 5.6), 4.0, 1.6, "梯度矩阵 $G_t$\n(隐藏层 2D 权重)", "#f9fafb", "#6b7280")
    box(ax, (5.6, 5.6), 5.0, 1.6, "动量与 Nesterov 修正\n$M_t=\\beta M_{t-1}+G_t$\n$B_t=G_t+\\beta M_t$", "#eff6ff", C["blue"], fs=8.8)
    box(ax, (11.8, 5.6), 5.6, 1.6, "Newton-Schulz ×5\n$O_t=\\mathrm{NS}(B_t)\\approx UV^\\top$\n奇异值向 1 靠近", "#fef2f2", C["red"], fs=9)
    box(ax, (18.6, 5.6), 6.6, 1.6, "尺度对齐 (Moonlight)\n$\\times 0.2\\sqrt{\\max(m,n)}$\nRMS 对齐 AdamW → 共享 lr", "#f0fdf4", C["green"], fs=9)
    arrow(ax, (4.5, 6.4), (5.6, 6.4)); arrow(ax, (10.6, 6.4), (11.8, 6.4)); arrow(ax, (17.4, 6.4), (18.6, 6.4))
    box(ax, (5.6, 1.6), 8.2, 1.5, "embedding / LM head / 标量 / 偏置\n→ 交给 AdamW", "#f9fafb", "#6b7280", fs=9)
    box(ax, (15.6, 1.6), 9.6, 1.5, "状态只有一份动量 $M_t$\n优化器显存约为 AdamW 的一半", "#fff7ed", C["amber"], fs=9)
    ax.text(13, 8.4, "Muon 一步的数据流", ha="center", fontsize=12.5, fontweight="bold")
    save(fig, "5-Muon与矩阵正交化/5.1-Muon机制/images/fig-muon-pipeline.png")


# ============ 5.1.2 谱范数视角 ============
def fig_norms():
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.8))
    th = np.linspace(0, 2 * np.pi, 300)
    axes[0].plot(np.cos(th), np.sin(th), color=C["blue"], lw=2)
    axes[0].arrow(0, 0, 0.42, 0.62, head_width=0.07, color=C["red"])
    axes[0].set_title("$\\ell_2$ 球 → 梯度下降\n方向 $= -g/\\|g\\|$")
    s = np.linspace(-1, 1, 100)
    axes[1].plot(s, np.ones(100), color=C["blue"], lw=2); axes[1].plot(s, -np.ones(100), color=C["blue"], lw=2)
    axes[1].plot(np.ones(100), s, color=C["blue"], lw=2); axes[1].plot(-np.ones(100), s, color=C["blue"], lw=2)
    axes[1].arrow(0, 0, 0.62, 0.62, head_width=0.07, color=C["red"])
    axes[1].set_title("$\\ell_\\infty$ 球 → signSGD\n每个坐标拉满")
    s1 = np.linspace(0, 1, 60)
    axes[2].plot(s1, np.minimum(1, 1 / np.maximum(s1, 1e-6)) * 0 + 1, color=C["blue"], lw=2)
    axes[2].add_patch(Rectangle((0, 0), 1, 1, fill=False, ec=C["blue"], lw=2))
    axes[2].scatter([1], [1], color=C["red"], s=52, zorder=5)
    axes[2].annotate("谱范数约束下的最远点:\n$\\sigma_1=\\sigma_2=1$ → 正交矩阵", (0.02, 1.12), fontsize=8.8, color=C["red"])
    axes[2].set_title("谱范数球(奇异值空间)\n→ 正交化更新")
    for ax in axes:
        ax.set_aspect("equal"); ax.grid(True)
        if ax is axes[2]:
            ax.set_xlim(-0.1, 1.35); ax.set_ylim(-0.1, 1.5)
            ax.set_xlabel("$\\sigma_1$"); ax.set_ylabel("$\\sigma_2$")
    save(fig, "5-Muon与矩阵正交化/5.1-Muon机制/images/fig-norm-balls.png")


# ============ 5.2.1 Moonlight ============
def fig_moonlight():
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.0))
    t = np.linspace(0, 100, 400)  # 100B token
    adamw = 3.9 * np.exp(-t / 34) + 2.42
    muon_nowd = 3.75 * np.exp(-t / 26) + 2.44 + 0.10 * np.clip((t - 62) / 38, 0, 1)
    muon_wd = 3.75 * np.exp(-t / 26) + 2.33
    axes[0].plot(t, adamw, color=C["gray"], lw=1.8, label="AdamW")
    axes[0].plot(t, muon_nowd, color=C["red"], lw=1.8, label="Muon 无 weight decay")
    axes[0].plot(t, muon_wd, color=C["blue"], lw=1.8, label="Muon + weight decay")
    axes[0].annotate("weight decay 抑制权重 RMS 增长\n验证损失更低(形态示意)", (38, 3.35), fontsize=8.8, color=C["red"])
    axes[0].set_xlabel("训练 token (B)"); axes[0].set_ylabel("验证损失(示意)")
    axes[0].set_title("800M 模型 / 100B token 过训练(按论文 Figure 2 重绘示意)")
    axes[0].legend(fontsize=8.8)
    fl = np.logspace(18.5, 20.5, 60)
    la = 1.9 * fl ** -0.052 + 2.60
    lm = 1.9 * (fl / 0.52) ** -0.052 + 2.60
    axes[1].plot(fl, la, color=C["gray"], lw=1.8, label="AdamW 缩放律")
    axes[1].plot(fl, lm, color=C["blue"], lw=1.8, label="Muon 缩放律")
    axes[1].set_xscale("log")
    axes[1].annotate("同一损失, Muon 约需 52% FLOPs\n(compute-optimal 口径)", (4e18, 2.758), fontsize=9, color=C["blue"])
    axes[1].set_ylim(2.752, 2.81)
    axes[1].set_xlabel("训练 FLOPs"); axes[1].set_ylabel("语言模型损失(示意)")
    axes[1].set_title("Moonlight 的缩放律对比(按论文 Figure 1a 重绘示意)")
    axes[1].legend(fontsize=8.8)
    save(fig, "5-Muon与矩阵正交化/5.2-规模化与变体/images/fig-moonlight.png")


# ============ 5.2.2 K2 MuonClip ============
def fig_qkclip():
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.9), sharey=True)
    t = np.linspace(0, 100, 500)
    rng = np.random.default_rng(2)
    logit_raw = 60 * np.exp(t / 30) * (1 + rng.normal(0, 0.05, 500))
    axes[0].plot(t, logit_raw, color=C["red"], lw=1.5)
    axes[0].axhline(100, color="#9ca3af", ls="--", lw=1)
    axes[0].axhline(1000, color=C["red"], ls=":", lw=1)
    axes[0].set_yscale("log")
    axes[0].set_title("原版 Muon: 53B 总参 / 9B 激活实验最大 logit 冲过 $10^3$")
    axes[0].set_xlabel("训练进度 %"); axes[0].set_ylabel("最大注意力 logit (log)")
    clipped = np.minimum(logit_raw, 100.0)
    decay_start = 30
    mask = t > decay_start
    clipped[mask] = np.minimum(clipped[mask], 100 * np.exp(-(t[mask] - 30) / 55) + 28)
    axes[1].plot(t, clipped, color=C["blue"], lw=1.5)
    axes[1].axhline(100, color=C["red"], ls="--", lw=1.2)
    axes[1].annotate("$\\tau=100$ 封顶", (58, 130), fontsize=9.5, color=C["red"])
    axes[1].annotate("约 30% 进度后\nlogit 回落至稳定区间", (4, 150), fontsize=9, color=C["green"])
    axes[1].set_title("Kimi K2 + QK-Clip: 封顶后回落(按报告 Figure 2 重绘示意)")
    axes[1].set_xlabel("训练进度 %")
    save(fig, "5-Muon与矩阵正交化/5.2-规模化与变体/images/fig-qkclip.png")


# ============ 5.2.3 变体谱系 ============
def fig_muon_variants():
    fig, ax = plt.subplots(figsize=(12, 6.4))
    clean_ax(ax, (0, 30), (0, 19))
    box(ax, (12.4, 8.6), 5.4, 1.8, "Muon (2024)\n动量 + Newton-Schulz 正交化", "#fee2e2", C["red"], fs=10)
    box(ax, (1.0, 14.4), 8.6, 1.9, "改「正交化之前」喂什么\nMuon2: Adam 式二阶矩预条件\nMousse: Shampoo 白化坐标\nPolarGrad: 极分解矩阵预条件", "#eff6ff", C["blue"], fs=8.2)
    box(ax, (1.0, 9.2), 8.6, 1.9, "改「正交化之后」怎么缩放\nNorMuon: 逐神经元二阶矩\nAdaMuon: 逐元素自适应", "#f0fdf4", C["green"], fs=9)
    box(ax, (1.0, 4.0), 8.6, 2.2, "改「正交化怎么算」\nPolarExpress: 优化 NS 系数\nTurbo-Muon: AOL 预条件省一步\nDion: 幂迭代替代 NS(分片友好)", "#fff7ed", C["amber"], fs=9)
    box(ax, (20.6, 14.4), 8.6, 1.9, "理论框架\nOld Optimizer New Norm\nScion (LMO) / Gluon (统一框架)", "#f5f3ff", C["purple"], fs=9)
    box(ax, (20.6, 9.2), 8.6, 1.9, "规模化落地\nMoonlight (16B, +wd +RMS 对齐)\nKimi K2 MuonClip (1T, QK-Clip)", "#fdf2f8", "#db2777", fs=9)
    box(ax, (20.6, 4.0), 8.6, 2.2, "分布式与复用\n分布式 Muon (ZeRO-1, Moonlight)\nMuonBP: 块周期正交化\nCacheMuon: 跨步复用极因子", "#f0f9ff", "#0284c7", fs=9)
    for p in [(9.6, 15.3), (9.6, 10.1), (9.6, 5.1), (20.6, 15.3), (20.6, 10.1), (20.6, 5.1)]:
        arrow(ax, (15.1 if p[0] < 15 else 14.9, 9.5), p, color="#9ca3af", lw=1.2)
    ax.text(15, 17.8, "Muon 生态的四个改法与两条外圈(截至 2026 年 11 月)", ha="center", fontsize=12.5, fontweight="bold")
    ax.text(15, 0.9, "Freon / Kaon (2026.05) 挑战精确几何是性能主因的解释", ha="center", fontsize=9, color=C["gray"])
    save(fig, "5-Muon与矩阵正交化/5.2-规模化与变体/images/fig-muon-variants.png")


# ============ 6.1.1 选型决策 ============
def fig_decision_tree():
    fig, ax = plt.subplots(figsize=(11.6, 6.2))
    clean_ax(ax, (0, 30), (0, 19))
    box(ax, (12.2, 16.9), 5.6, 1.5, "任务是什么?", "#f9fafb", "#374151", fs=10.5)
    box(ax, (3.0, 13.4), 8.0, 1.5, "预训练 / 中训练\n(从零或续训大模型)", "#eff6ff", C["blue"])
    box(ax, (19.0, 13.4), 8.0, 1.5, "微调 / 后训练\n(SFT, RLHF, LoRA)", "#f0fdf4", C["green"])
    arrow(ax, (14.2, 16.9), (7.0, 14.9)); arrow(ax, (15.8, 16.9), (23.0, 14.9))
    box(ax, (1.0, 9.9), 7.2, 1.6, "显存是否吃紧?", "#f9fafb", "#374151")
    arrow(ax, (6.0, 13.4), (4.6, 11.5))
    box(ax, (9.6, 9.7), 8.4, 2.0, "不紧 → 默认基线\n调好的 AdamW (β 与 wd 分别调)\n或 Muon+AdamW 混合", "#fff7ed", C["amber"], fs=9)
    arrow(ax, (8.2, 10.7), (9.6, 10.7))
    box(ax, (1.0, 5.9), 7.6, 2.4, "紧 → 按缺口选\n8-bit Adam / Adafactor\nGaLore(低秩) / Lion\n或 ZeRO 分片绕开", "#fef2f2", C["red"], fs=9)
    arrow(ax, (4.6, 9.9), (4.6, 8.3))
    box(ax, (9.6, 5.9), 8.4, 2.4, "要追极限效率?\nMuon 系(隐藏层矩阵)\nSOAP/Shampoo(高数据比可试)\n先小规模基准验证", "#f5f3ff", C["purple"], fs=9)
    arrow(ax, (13.8, 9.7), (13.8, 8.3))
    box(ax, (19.0, 9.9), 8.2, 2.2, "微调先用 AdamW 基线\n全量 SFT 与 LoRA 分别扫 lr\nLion / 8-bit Adam 可比较\n注意预训练优化器的连续性", "#fdf2f8", "#db2777", fs=9)
    arrow(ax, (23.0, 13.4), (23.2, 12.1))
    ax.text(15, 0.8, "任何替换 AdamW 的决定都先做同预算对照实验; 文献里的加速比口径差异极大", ha="center", fontsize=9.5, color=C["red"])
    ax.set_title("优化器选型的粗粒度决策路径")
    save(fig, "6-选型与实践/6.1-实践指南/images/fig-decision-tree.png")


# ============ 6.1.2 真实日程 ============
def fig_real_schedules():
    fig, ax = plt.subplots(figsize=(10.8, 4.2))
    # DeepSeek-V3: 末 500B 前 333B 保持 2.2e-5, 后 167B 切换为 7.3e-6 恒定
    tt = np.linspace(10, 14.3, 100)
    lr_cos = 0.22 + 0.99 * (1 + np.cos(np.pi * (tt - 10) / 4.3))
    t_ds = np.concatenate([[0, 0.06], tt, [14.3, 14.633, 14.633, 14.8]])
    lr_ds = np.concatenate([[0, 2.2], lr_cos, [0.22, 0.22, 0.073, 0.073]])
    ax.plot(t_ds, lr_ds, color=C["blue"], lw=2, label="DeepSeek-V3 (AdamW, 14.8T token)")
    # Kimi K2: 15.5T token, warmup 0.03T, 恒定 2e-4 到 10T, cosine 到 2e-5
    t_k2 = np.concatenate([[0, 0.03, 10], np.linspace(10, 15.5, 100)])
    lr_k2 = np.concatenate([[0, 2.0, 2.0], 0.2 + 0.9 * (1 + np.cos(np.pi * (np.linspace(10, 15.5, 100) - 10) / 5.5))])
    ax.plot(t_k2, lr_k2, color=C["red"], lw=2, label="Kimi K2 (MuonClip + WSD, 15.5T token)")
    # LLaMA-2: 2T token cosine 到 10%
    t_l = np.linspace(0, 2, 120)
    lr_l = np.maximum(0.1, 0.5 * (1 + np.cos(np.pi * np.clip((t_l - 0.006) / 2, 0, 1)))) * 3.0
    ax.plot(t_l, lr_l, color=C["green"], lw=2, label="LLaMA-2 (AdamW, cosine→10%, 2T token)")
    ax.set_xlabel("训练 token (T)"); ax.set_ylabel("学习率 ($10^{-4}$)")
    ax.set_title("三个真实预训练的学习率日程(按各技术报告数值绘制)")
    ax.legend(fontsize=9)
    save(fig, "6-选型与实践/6.1-实践指南/images/fig-real-schedules.png")


if __name__ == "__main__":
    fig_timeline()
    fig_gd_vs_sgd()
    fig_momentum()
    fig_adagrad_rmsprop()
    fig_adam_anatomy()
    fig_adamw_flow()
    fig_amsgrad_flat()
    fig_memory()
    fig_blockwise()
    fig_loss_spike()
    fig_lr_schedules()
    fig_mup()
    fig_adafactor()
    fig_lion()
    fig_sophia()
    fig_kfac()
    fig_shampoo_soap()
    fig_newton_schulz()
    fig_muon_pipeline()
    fig_norms()
    fig_moonlight()
    fig_qkclip()
    fig_muon_variants()
    fig_decision_tree()
    fig_real_schedules()
    print("ALL FIGURES DONE")
