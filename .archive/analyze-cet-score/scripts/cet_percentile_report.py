#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime as dt
import html
import math
import re
from pathlib import Path
from statistics import NormalDist


SOURCE_URL = "https://cet.neea.edu.cn/html1/folder/19081/5124-1.htm"

LEVEL_LABELS = {
    "cet4": "CET-4 四级",
    "cet6": "CET-6 六级",
}

METRIC_LABELS = {
    "listening": "听力",
    "reading": "阅读",
    "writing_translation": "翻译和写作",
    "total": "总分",
}

MAX_SCORES = {
    "listening": 249,
    "reading": 249,
    "writing_translation": 212,
    "total": 710,
}

NORM_TABLES = {
    "cet4": {
        "listening": [
            (100, 1), (110, 2), (120, 3), (130, 7), (140, 12),
            (150, 18), (160, 26), (170, 37), (180, 48), (190, 59),
            (200, 70), (210, 82), (220, 91), (230, 97), (240, 99),
        ],
        "reading": [
            (100, 1), (110, 2), (120, 4), (130, 9), (140, 17),
            (150, 26), (160, 37), (170, 48), (180, 62), (190, 72),
            (200, 82), (210, 90), (220, 96), (230, 98), (240, 99),
        ],
        "writing_translation": [
            (95, 1), (103, 2), (111, 4), (119, 8), (127, 16),
            (135, 27), (143, 42), (151, 58), (159, 72), (167, 86),
            (175, 94), (183, 98), (191, 99),
        ],
        "total": [
            (330, 1), (350, 2), (370, 4), (390, 7), (410, 11),
            (430, 17), (450, 25), (470, 34), (490, 44), (510, 55),
            (530, 65), (550, 74), (570, 83), (590, 90), (610, 95),
            (630, 98), (650, 99),
        ],
    },
    "cet6": {
        "listening": [
            (100, 2), (110, 5), (120, 9), (130, 13), (140, 19),
            (150, 26), (160, 37), (170, 47), (180, 59), (190, 69),
            (200, 78), (210, 86), (220, 92), (230, 97), (240, 99),
        ],
        "reading": [
            (110, 1), (120, 2), (130, 3), (140, 5), (150, 9),
            (160, 14), (170, 22), (180, 28), (190, 40), (200, 54),
            (210, 69), (220, 83), (230, 93), (240, 98),
        ],
        "writing_translation": [
            (85, 1), (93, 3), (101, 6), (109, 14), (117, 24),
            (125, 38), (133, 51), (141, 66), (149, 79), (157, 88),
            (165, 93), (173, 97), (181, 99),
        ],
        "total": [
            (330, 1), (350, 2), (370, 4), (390, 6), (410, 10),
            (430, 16), (450, 23), (470, 33), (490, 42), (510, 53),
            (530, 66), (550, 76), (570, 84), (590, 90), (610, 95),
            (630, 98), (650, 99),
        ],
    },
}


def normalize_level(raw: str) -> str:
    value = raw.strip().lower().replace("_", "-")
    if value in {"4", "cet4", "cet-4", "四级"}:
        return "cet4"
    if value in {"6", "cet6", "cet-6", "六级"}:
        return "cet6"
    raise ValueError("level 必须是 cet4/四级 或 cet6/六级")


def format_score(value: float) -> str:
    if abs(value - round(value)) < 1e-9:
        return str(int(round(value)))
    return f"{value:.1f}"


def format_percent(value: float) -> str:
    if abs(value - round(value)) < 0.05:
        return f"{round(value):.0f}%"
    return f"{value:.1f}%"


def slug(value: str) -> str:
    text = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return text or "chart"


def validate_score(metric: str, score: float) -> None:
    max_score = MAX_SCORES[metric]
    if score < 0 or score > max_score:
        label = METRIC_LABELS[metric]
        raise ValueError(f"{label}分数 {format_score(score)} 超出范围 0-{max_score}")


def percentile_from_table(points: list[tuple[int, int]], score: float) -> tuple[float, str]:
    points = sorted(points)
    first_score, first_pct = points[0]
    last_score, last_pct = points[-1]

    if score <= first_score:
        if score == first_score:
            return float(first_pct), f"表中精确值 {first_pct}%"
        return float(first_pct), f"低于表中最低明确分 {first_score}，按不高于 {first_pct}% 解释"

    if score >= last_score:
        if score == last_score:
            return float(last_pct), f"表中精确值 {last_pct}%"
        return float(last_pct), f"高于表中最高明确分 {last_score}，按不低于 {last_pct}% 解释"

    for (left_score, left_pct), (right_score, right_pct) in zip(points, points[1:]):
        if left_score <= score <= right_score:
            if score == left_score:
                return float(left_pct), f"表中精确值 {left_pct}%"
            if score == right_score:
                return float(right_pct), f"表中精确值 {right_pct}%"
            ratio = (score - left_score) / (right_score - left_score)
            estimate = left_pct + ratio * (right_pct - left_pct)
            return estimate, f"官方表区间 {left_pct}%~{right_pct}%"

    raise RuntimeError("无法匹配百分位区间")


def fit_normal(points: list[tuple[int, int]]) -> tuple[float, float]:
    normal = NormalDist()
    samples = [(normal.inv_cdf(p / 100), float(score)) for score, p in points if 0 < p < 100]
    z_mean = sum(z for z, _ in samples) / len(samples)
    score_mean = sum(score for _, score in samples) / len(samples)
    denominator = sum((z - z_mean) ** 2 for z, _ in samples)
    if denominator == 0:
        raise RuntimeError("无法拟合正态分布")
    sd = sum((z - z_mean) * (score - score_mean) for z, score in samples) / denominator
    mean = score_mean - sd * z_mean
    if sd <= 0:
        raise RuntimeError("正态分布标准差拟合异常")
    return mean, sd


def pdf(x: float, mean: float, sd: float) -> float:
    z = (x - mean) / sd
    return math.exp(-0.5 * z * z) / (sd * math.sqrt(2 * math.pi))


def svg_text(x: float, y: float, text: str, size: int = 14, anchor: str = "start", weight: str = "400") -> str:
    safe = html.escape(text)
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" '
        f'font-weight="{weight}" text-anchor="{anchor}">{safe}</text>'
    )


def render_chart(
    *,
    path: Path,
    level: str,
    metric: str,
    score: float,
    percentile: float,
    band: str,
    mean: float,
    sd: float,
) -> None:
    width, height = 760, 390
    left, right, top, bottom = 64, 28, 56, 66
    plot_w = width - left - right
    plot_h = height - top - bottom
    max_score = MAX_SCORES[metric]

    x_min = max(0.0, mean - 3.4 * sd)
    x_max = min(float(max_score), mean + 3.4 * sd)
    if score < x_min:
        x_min = max(0.0, score - 0.08 * (x_max - x_min))
    if score > x_max:
        x_max = min(float(max_score), score + 0.08 * (x_max - x_min))
    if x_max <= x_min:
        x_min, x_max = 0.0, float(max_score)

    xs = [x_min + (x_max - x_min) * i / 240 for i in range(241)]
    ys = [pdf(x, mean, sd) for x in xs]
    y_max = max(ys) * 1.12

    def x_to_px(x: float) -> float:
        return left + (x - x_min) / (x_max - x_min) * plot_w

    def y_to_px(y: float) -> float:
        return top + plot_h - y / y_max * plot_h

    curve = " ".join(f"{x_to_px(x):.2f},{y_to_px(y):.2f}" for x, y in zip(xs, ys))
    baseline = top + plot_h
    clipped_score = min(max(score, x_min), x_max)
    marker_x = x_to_px(clipped_score)
    marker_y = y_to_px(pdf(clipped_score, mean, sd))

    shaded_points = [(x, y) for x, y in zip(xs, ys) if x <= clipped_score]
    if shaded_points and shaded_points[-1][0] < clipped_score:
        shaded_points.append((clipped_score, pdf(clipped_score, mean, sd)))
    if shaded_points:
        shade = (
            f"{x_to_px(shaded_points[0][0]):.2f},{baseline:.2f} "
            + " ".join(f"{x_to_px(x):.2f},{y_to_px(y):.2f}" for x, y in shaded_points)
            + f" {x_to_px(shaded_points[-1][0]):.2f},{baseline:.2f}"
        )
    else:
        shade = ""

    tick_count = 6
    ticks = [x_min + (x_max - x_min) * i / (tick_count - 1) for i in range(tick_count)]
    tick_svg = []
    for tick in ticks:
        tx = x_to_px(tick)
        tick_svg.append(f'<line x1="{tx:.1f}" y1="{baseline:.1f}" x2="{tx:.1f}" y2="{baseline + 6:.1f}" stroke="#64748b"/>')
        tick_svg.append(svg_text(tx, baseline + 24, format_score(tick), 12, "middle"))

    title = f"{LEVEL_LABELS[level]} {METRIC_LABELS[metric]}：{format_score(score)} 分"
    subtitle = f"约优于常模群体 {format_percent(percentile)} 的考生；{band}"
    mean_label = f"拟合均值 {format_score(mean)}，标准差 {format_score(sd)}"

    elements = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        "<style>text{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI','PingFang SC','Microsoft YaHei',sans-serif;fill:#0f172a} .muted{fill:#475569}</style>",
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        svg_text(left, 30, title, 20, "start", "700"),
        svg_text(left, 52, subtitle, 13),
        f'<line x1="{left}" y1="{baseline:.1f}" x2="{width - right}" y2="{baseline:.1f}" stroke="#334155" stroke-width="1.2"/>',
        f'<line x1="{left}" y1="{top}" x2="{left}" y2="{baseline:.1f}" stroke="#cbd5e1" stroke-width="1"/>',
        *tick_svg,
    ]
    if shade:
        elements.append(f'<polygon points="{shade}" fill="#bfdbfe" opacity="0.62"/>')
    elements.extend([
        f'<polyline points="{curve}" fill="none" stroke="#2563eb" stroke-width="3" stroke-linejoin="round"/>',
        f'<line x1="{marker_x:.1f}" y1="{baseline:.1f}" x2="{marker_x:.1f}" y2="{top:.1f}" stroke="#dc2626" stroke-width="2.2" stroke-dasharray="5 4"/>',
        f'<circle cx="{marker_x:.1f}" cy="{marker_y:.1f}" r="5" fill="#dc2626" stroke="#ffffff" stroke-width="2"/>',
        svg_text(marker_x, max(top + 16, marker_y - 12), f"{format_score(score)} 分", 13, "middle", "700"),
        svg_text(width - right, height - 22, mean_label, 12, "end"),
        svg_text(left, height - 22, "阴影面积表示估算百分位", 12, "start"),
        "</svg>",
    ])
    path.write_text("\n".join(elements), encoding="utf-8")


def build_result(level: str, metric: str, score: float) -> dict[str, object]:
    validate_score(metric, score)
    points = NORM_TABLES[level][metric]
    percentile, band = percentile_from_table(points, score)
    mean, sd = fit_normal(points)
    return {
        "level": level,
        "metric": metric,
        "score": score,
        "percentile": percentile,
        "band": band,
        "mean": mean,
        "sd": sd,
    }


def markdown_report(level: str, results: list[dict[str, object]], warnings: list[str]) -> str:
    generated = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [
        f"# {LEVEL_LABELS[level]} 成绩常模百分位分析",
        "",
        f"- 生成时间：{generated}",
        f"- 数据来源：中国教育考试网 CET 分数解释：{SOURCE_URL}",
        "- 解释口径：百分位表示该分数约优于常模群体中多少比例的考生；表间分数使用线性插值得到单点估计。",
        "- 图示口径：正态曲线由官方常模百分位表点拟合，仅用于可视化分数位置。",
        "",
    ]
    if warnings:
        lines.append("## 注意")
        lines.append("")
        for warning in warnings:
            lines.append(f"- {warning}")
        lines.append("")

    lines.extend([
        "## 结果汇总",
        "",
        "| 项目 | 分数 | 估算百分位 | 官方表口径 | 解读 |",
        "|---|---:|---:|---|---|",
    ])
    for result in results:
        metric = str(result["metric"])
        score = float(result["score"])
        percentile = float(result["percentile"])
        band = str(result["band"])
        lines.append(
            f"| {METRIC_LABELS[metric]} | {format_score(score)} | {format_percent(percentile)} | "
            f"{band} | 约优于常模群体 {format_percent(percentile)} 的考生 |"
        )

    lines.extend(["", "## 分布位置图", ""])
    for result in results:
        metric = str(result["metric"])
        image_path = f"charts/{slug(metric)}.svg"
        lines.append(f"### {METRIC_LABELS[metric]}")
        lines.append("")
        lines.append(f"![{METRIC_LABELS[metric]} 分布位置图]({image_path})")
        lines.append("")
    return "\n".join(lines)


def html_report(level: str, results: list[dict[str, object]], warnings: list[str]) -> str:
    generated = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    rows = []
    for result in results:
        metric = str(result["metric"])
        score = float(result["score"])
        percentile = float(result["percentile"])
        band = str(result["band"])
        rows.append(
            "<tr>"
            f"<td>{html.escape(METRIC_LABELS[metric])}</td>"
            f"<td>{format_score(score)}</td>"
            f"<td>{format_percent(percentile)}</td>"
            f"<td>{html.escape(band)}</td>"
            f"<td>约优于常模群体 {format_percent(percentile)} 的考生</td>"
            "</tr>"
        )

    warning_html = ""
    if warnings:
        items = "".join(f"<li>{html.escape(warning)}</li>" for warning in warnings)
        warning_html = f"<section><h2>注意</h2><ul>{items}</ul></section>"

    chart_html = []
    for result in results:
        metric = str(result["metric"])
        chart_html.append(
            f"<section><h2>{html.escape(METRIC_LABELS[metric])}</h2>"
            f'<img src="charts/{slug(metric)}.svg" alt="{html.escape(METRIC_LABELS[metric])} 分布位置图">'
            "</section>"
        )

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(LEVEL_LABELS[level])} 成绩常模百分位分析</title>
  <style>
    body {{ margin: 0; background: #f8fafc; color: #0f172a; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif; }}
    main {{ max-width: 980px; margin: 0 auto; padding: 36px 22px 56px; }}
    h1 {{ margin: 0 0 12px; font-size: 30px; }}
    h2 {{ margin: 30px 0 14px; font-size: 20px; }}
    p, li {{ line-height: 1.72; }}
    .meta {{ margin: 6px 0; color: #475569; }}
    table {{ width: 100%; border-collapse: collapse; background: #ffffff; border: 1px solid #e2e8f0; }}
    th, td {{ padding: 12px 14px; border-bottom: 1px solid #e2e8f0; text-align: left; }}
    th {{ background: #e2e8f0; }}
    img {{ width: 100%; max-width: 760px; height: auto; display: block; background: #ffffff; border: 1px solid #e2e8f0; }}
    a {{ color: #1d4ed8; }}
  </style>
</head>
<body>
<main>
  <h1>{html.escape(LEVEL_LABELS[level])} 成绩常模百分位分析</h1>
  <p class="meta">生成时间：{generated}</p>
  <p class="meta">数据来源：<a href="{SOURCE_URL}">中国教育考试网 CET 分数解释</a></p>
  <p>百分位表示该分数约优于常模群体中多少比例的考生；表间分数使用线性插值得到单点估计。正态曲线由官方常模百分位表点拟合，仅用于可视化分数位置。</p>
  {warning_html}
  <section>
    <h2>结果汇总</h2>
    <table>
      <thead><tr><th>项目</th><th>分数</th><th>估算百分位</th><th>官方表口径</th><th>解读</th></tr></thead>
      <tbody>{''.join(rows)}</tbody>
    </table>
  </section>
  {''.join(chart_html)}
</main>
</body>
</html>
"""


def write_reports(level: str, results: list[dict[str, object]], output: Path, warnings: list[str]) -> tuple[Path, Path]:
    output.mkdir(parents=True, exist_ok=True)
    charts = output / "charts"
    charts.mkdir(exist_ok=True)

    for result in results:
        metric = str(result["metric"])
        render_chart(
            path=charts / f"{slug(metric)}.svg",
            level=level,
            metric=metric,
            score=float(result["score"]),
            percentile=float(result["percentile"]),
            band=str(result["band"]),
            mean=float(result["mean"]),
            sd=float(result["sd"]),
        )

    md_path = output / "report.md"
    html_path = output / "report.html"
    md_path.write_text(markdown_report(level, results, warnings), encoding="utf-8")
    html_path.write_text(html_report(level, results, warnings), encoding="utf-8")
    return md_path, html_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate CET score percentile report with normal distribution charts.")
    parser.add_argument("--level", default="cet4", help="cet4/四级 or cet6/六级")
    parser.add_argument("--total", type=float, help="CET total reported score, max 710")
    parser.add_argument("--listening", type=float, help="Listening reported score, max 249")
    parser.add_argument("--reading", type=float, help="Reading reported score, max 249")
    parser.add_argument("--writing-translation", "--writing_translation", dest="writing_translation", type=float, help="Writing and translation reported score, max 212")
    parser.add_argument("--output", default="./output", type=Path, help="Output directory for report.md, report.html, and charts")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    level = normalize_level(args.level)
    component_scores = {
        "listening": args.listening,
        "reading": args.reading,
        "writing_translation": args.writing_translation,
    }
    provided_components = [name for name, value in component_scores.items() if value is not None]
    warnings: list[str] = []

    if provided_components and len(provided_components) != 3:
        missing = [METRIC_LABELS[name] for name, value in component_scores.items() if value is None]
        raise SystemExit(f"如果提供单项成绩，必须同时提供听力、阅读、翻译和写作。缺少：{', '.join(missing)}")

    if not provided_components and args.total is None:
        raise SystemExit("必须提供总分，或同时提供听力、阅读、翻译和写作三个单项成绩")

    results: list[dict[str, object]] = []
    if provided_components:
        for metric in ("listening", "reading", "writing_translation"):
            results.append(build_result(level, metric, float(component_scores[metric])))
        component_total = sum(float(component_scores[metric]) for metric in ("listening", "reading", "writing_translation"))
        total_score = float(args.total) if args.total is not None else component_total
        if args.total is not None and abs(total_score - component_total) >= 0.5:
            warnings.append(
                f"用户提供总分 {format_score(total_score)}，三个单项合计 {format_score(component_total)}；总分行按用户提供总分计算。"
            )
        results.append(build_result(level, "total", total_score))
    else:
        results.append(build_result(level, "total", float(args.total)))

    md_path, html_path = write_reports(level, results, args.output, warnings)
    print(f"Markdown report: {md_path}")
    print(f"HTML report: {html_path}")
    print("Summary:")
    for result in results:
        metric = str(result["metric"])
        print(
            f"- {METRIC_LABELS[metric]} {format_score(float(result['score']))} 分："
            f"{format_percent(float(result['percentile']))}（{result['band']}）"
        )


if __name__ == "__main__":
    main()
