"""Write the assessment as Markdown or HTML (for people) and CSV (for spreadsheets)."""

from __future__ import annotations

import csv
from html import escape
from pathlib import Path

from migtool.inventory import Server
from migtool.sizing import SizingResult
from migtool.strategy import Recommendation

Row = tuple[int, Server, Recommendation, SizingResult]


def is_retired(rec: Recommendation) -> bool:
    return rec.strategy.startswith("Retire")


def summarise(rows: list[Row]) -> tuple[float, list[int], dict[str, int]]:
    """Total monthly cost (excluding retirements), wave numbers, and servers per strategy."""
    total = sum(r[3].monthly_cost for r in rows if not is_retired(r[2]))
    waves = sorted({r[0] for r in rows})
    by_strategy: dict[str, int] = {}
    for _, _, rec, _ in rows:
        by_strategy[rec.strategy] = by_strategy.get(rec.strategy, 0) + 1
    return total, waves, dict(sorted(by_strategy.items()))


def vm_label(rec: Recommendation, size: SizingResult) -> str:
    if is_retired(rec):
        return "–"
    return f"{size.sku.name} ({size.sku.vcpu} vCPU / {size.sku.memory_gb:g} GB)"


def cost_label(rec: Recommendation, size: SizingResult) -> str:
    return "0.00" if is_retired(rec) else f"{size.monthly_cost:,.2f}"


def write_csv(rows: list[Row], path: Path) -> None:
    with path.open("w", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(
            [
                "wave",
                "hostname",
                "os",
                "workloads",
                "strategy",
                "target",
                "vm_sku",
                "vcpu",
                "memory_gb",
                "disks",
                "est_monthly_usd",
                "risks",
            ]
        )
        for wave, s, rec, size in rows:
            writer.writerow(
                [
                    wave,
                    s.hostname,
                    f"{s.os} {s.os_version}",
                    " ".join(s.workloads),
                    rec.strategy,
                    rec.target,
                    size.sku.name,
                    size.sku.vcpu,
                    size.sku.memory_gb,
                    " ".join(f"{m}:{t}" for m, t, _ in size.disks),
                    0 if is_retired(rec) else size.monthly_cost,
                    " | ".join(rec.risks),
                ]
            )


def write_markdown(rows: list[Row], path: Path) -> None:
    total, waves, by_strategy = summarise(rows)

    lines = [
        "# Azure migration assessment",
        "",
        f"**Servers assessed:** {len(rows)} · **Waves:** {len(waves)} · "
        f"**Estimated run cost (IaaS sizing):** ${total:,.2f}/month",
        "",
        "> Prices are sample figures from `data/azure_vm_skus.csv`; refresh them for your region.",
        "",
        "## Strategy mix",
        "",
        "| Strategy | Servers |",
        "|---|---|",
        *[f"| {k} | {v} |" for k, v in by_strategy.items()],
        "",
    ]
    for wave in waves:
        members = [r for r in rows if r[0] == wave]
        lines += [
            f"## Wave {wave}",
            "",
            "| Server | Workloads | Strategy | Azure target | VM size (IaaS) | $/month |",
            "|---|---|---|---|---|---|",
        ]
        for _, s, rec, size in members:
            lines.append(
                f"| {s.short_name} | {', '.join(s.workloads) or '–'} | {rec.strategy} | "
                f"{rec.target} | {vm_label(rec, size)} | {cost_label(rec, size)} |"
            )
        risks = [(s.short_name, r) for _, s, rec, _ in members for r in rec.risks]
        if risks:
            lines += ["", "**Risks / actions**", ""] + [f"- **{h}**: {r}" for h, r in risks]
        lines.append("")
    path.write_text("\n".join(lines))


HTML_STYLE = """
body { font-family: system-ui, -apple-system, "Segoe UI", sans-serif; margin: 2rem auto; max-width: 72rem;
       padding: 0 1rem; color: #1f2328; line-height: 1.45; }
h1 { margin-bottom: .25rem; }
.summary { font-size: 1.05rem; }
.note { color: #57606a; border-left: 3px solid #d0d7de; padding-left: .75rem; }
table { border-collapse: collapse; width: 100%; margin: .5rem 0 1rem; }
th, td { border: 1px solid #d0d7de; padding: .4rem .6rem; text-align: left; vertical-align: top; }
th { background: #f6f8fa; }
td.num { text-align: right; font-variant-numeric: tabular-nums; }
tr.retire td { color: #57606a; }
"""


def write_html(rows: list[Row], path: Path) -> None:
    """Self-contained HTML report (standard library only) for stakeholders who don't read Markdown."""
    total, waves, by_strategy = summarise(rows)

    def cells(*values: str, num: tuple[int, ...] = ()) -> str:
        return "".join(
            f'<td class="num">{escape(v)}</td>' if i in num else f"<td>{escape(v)}</td>"
            for i, v in enumerate(values)
        )

    out = [
        "<!DOCTYPE html>",
        '<html lang="en">',
        "<head>",
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        "<title>Azure migration assessment</title>",
        f"<style>{HTML_STYLE}</style>",
        "</head>",
        "<body>",
        "<h1>Azure migration assessment</h1>",
        f'<p class="summary"><strong>Servers assessed:</strong> {len(rows)} · '
        f"<strong>Waves:</strong> {len(waves)} · "
        f"<strong>Estimated run cost (IaaS sizing):</strong> ${total:,.2f}/month</p>",
        '<p class="note">Prices are sample figures from <code>data/azure_vm_skus.csv</code>; '
        "refresh them for your region.</p>",
        "<h2>Strategy mix</h2>",
        "<table>",
        "<thead><tr><th>Strategy</th><th>Servers</th></tr></thead>",
        "<tbody>",
        *[f"<tr>{cells(k, str(v), num=(1,))}</tr>" for k, v in by_strategy.items()],
        "</tbody>",
        "</table>",
    ]
    for wave in waves:
        members = [r for r in rows if r[0] == wave]
        out += [
            f'<h2 id="wave-{wave}">Wave {wave}</h2>',
            "<table>",
            "<thead><tr><th>Server</th><th>Workloads</th><th>Strategy</th><th>Azure target</th>"
            "<th>VM size (IaaS)</th><th>$/month</th></tr></thead>",
            "<tbody>",
        ]
        for _, s, rec, size in members:
            css = ' class="retire"' if is_retired(rec) else ""
            row = cells(
                s.short_name,
                ", ".join(s.workloads) or "–",
                rec.strategy,
                rec.target,
                vm_label(rec, size),
                cost_label(rec, size),
                num=(5,),
            )
            out.append(f"<tr{css}>{row}</tr>")
        out += ["</tbody>", "</table>"]
        risks = [(s.short_name, r) for _, s, rec, _ in members for r in rec.risks]
        if risks:
            out += ["<h3>Risks / actions</h3>", "<ul>"]
            out += [f"<li><strong>{escape(h)}</strong>: {escape(r)}</li>" for h, r in risks]
            out.append("</ul>")
    out += ["</body>", "</html>", ""]
    path.write_text("\n".join(out), encoding="utf-8")
