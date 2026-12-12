"""migtool: assess discovered servers and plan an Azure migration.

python -m migtool assess sample-data/inventory --out reports/
python -m migtool assess sample-data/inventory --out reports/ --format html
"""

from __future__ import annotations

import argparse
from pathlib import Path

from migtool.inventory import load_inventory
from migtool.report import write_csv, write_html, write_markdown
from migtool.sizing import load_skus, size_server
from migtool.strategy import recommend
from migtool.waves import plan_waves

DEFAULT_SKUS = Path(__file__).resolve().parent.parent / "data" / "azure_vm_skus.csv"


FORMATS = {"markdown": ("assessment.md", write_markdown), "html": ("assessment.html", write_html)}


def assess(inventory: Path, out: Path, skus_file: Path = DEFAULT_SKUS, fmt: str = "markdown") -> Path:
    servers = load_inventory(inventory)
    skus = load_skus(skus_file)
    rows = []
    for wave_no, wave in enumerate(plan_waves(servers), start=1):
        for server in wave:
            rows.append((wave_no, server, recommend(server), size_server(server, skus)))
    out.mkdir(parents=True, exist_ok=True)
    write_csv(rows, out / "assessment.csv")
    filename, writer = FORMATS[fmt]
    report = out / filename
    writer(rows, report)
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="migtool", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("assess", help="size, recommend and plan waves for an inventory")
    p.add_argument("inventory", type=Path, help="directory of *.json inventory records")
    p.add_argument("--out", type=Path, default=Path("reports"))
    p.add_argument("--skus", type=Path, default=DEFAULT_SKUS)
    p.add_argument(
        "--format", choices=sorted(FORMATS), default="markdown", help="human-readable report format"
    )
    args = parser.parse_args(argv)

    report = assess(args.inventory, args.out, args.skus, args.format)
    print(f"Assessment written to {report} and {report.with_name('assessment.csv')}")
    return 0
