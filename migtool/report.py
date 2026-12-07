"""Write the assessment as Markdown (for people) and CSV (for spreadsheets)."""

from __future__ import annotations

import csv
from pathlib import Path

from migtool.inventory import Server
from migtool.sizing import SizingResult
from migtool.strategy import Recommendation

Row = tuple[int, Server, Recommendation, SizingResult]


def is_retired(rec: Recommendation) -> bool:
    return rec.strategy.startswith("Retire")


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
    total = sum(r[3].monthly_cost for r in rows if not is_retired(r[2]))
    waves = sorted({r[0] for r in rows})
    by_strategy: dict[str, int] = {}
    for _, _, rec, _ in rows:
        by_strategy[rec.strategy] = by_strategy.get(rec.strategy, 0) + 1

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
        *[f"| {k} | {v} |" for k, v in sorted(by_strategy.items())],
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
            vm = (
                "–"
                if is_retired(rec)
                else f"{size.sku.name} ({size.sku.vcpu} vCPU / {size.sku.memory_gb:g} GB)"
            )
            cost = "0.00" if is_retired(rec) else f"{size.monthly_cost:,.2f}"
            lines.append(
                f"| {s.short_name} | {', '.join(s.workloads) or '–'} | {rec.strategy} | "
                f"{rec.target} | {vm} | {cost} |"
            )
        risks = [(s.short_name, r) for _, s, rec, _ in members for r in rec.risks]
        if risks:
            lines += ["", "**Risks / actions**", ""] + [f"- **{h}**: {r}" for h, r in risks]
        lines.append("")
    path.write_text("\n".join(lines))
