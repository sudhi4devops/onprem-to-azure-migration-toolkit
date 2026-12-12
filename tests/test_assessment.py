from pathlib import Path

import pytest

from migtool.cli import assess, main
from migtool.inventory import Server, load_inventory
from migtool.sizing import disk_tier, load_skus, required_vcpu, size_server
from migtool.strategy import recommend
from migtool.waves import dependency_edges, plan_waves

ROOT = Path(__file__).resolve().parents[1]
SKUS = load_skus(ROOT / "data" / "azure_vm_skus.csv")


def server(name="s1", **kw) -> Server:
    base = dict(
        hostname=f"{name}.corp",
        platform="linux",
        os="Red Hat Enterprise Linux",
        os_version="8.10",
        cpu_cores=4,
        cpu_utilisation_pct=50,
        memory_gb=16,
        disks=[{"mount": "/", "size_gb": 100}],
        ip_addresses=[],
        listening_ports=[22, 8080],
        dependencies=[],
        workloads=["java"],
    )
    base.update(kw)
    return Server(**base)


# ---------- sizing ----------
def test_vcpu_has_headroom_and_floor():
    assert required_vcpu(server(cpu_cores=8, cpu_utilisation_pct=50)) == 6  # 8 * 0.5 * 1.3
    assert required_vcpu(server(cpu_cores=8, cpu_utilisation_pct=1)) == 3  # 20% floor
    assert required_vcpu(server(cpu_cores=1, cpu_utilisation_pct=5)) == 2  # never below 2


def test_databases_get_memory_optimised_skus():
    result = size_server(server(workloads=["sqlserver"], memory_gb=32, cpu_cores=4), SKUS)
    assert result.sku.family == "memory"
    assert result.sku.memory_gb >= 32


def test_oracle_prefers_constrained_vcpu():
    result = size_server(
        server(workloads=["oracle"], cpu_cores=8, cpu_utilisation_pct=30, memory_gb=64), SKUS
    )
    assert result.sku.name == "Standard_E8-4s_v5"


def test_cheapest_fitting_sku_is_chosen():
    result = size_server(server(cpu_cores=4, cpu_utilisation_pct=50, memory_gb=16), SKUS)
    assert result.sku.name == "Standard_D4s_v5"


@pytest.mark.parametrize(("size", "tier"), [(50, "P6"), (128, "P10"), (129, "P15"), (2000, "P40")])
def test_disk_tiers(size, tier):
    assert disk_tier(size)[0] == tier


def test_oversized_disk_raises():
    with pytest.raises(ValueError):
        disk_tier(10_000)


# ---------- strategy ----------
@pytest.mark.parametrize(
    ("kw", "target"),
    [
        ({"workloads": ["sqlserver"]}, "Azure SQL Managed Instance"),
        ({"workloads": ["iis"]}, "Azure App Service (Windows)"),
        ({"workloads": ["postgresql"]}, "Azure Database for PostgreSQL – Flexible Server"),
        ({"workloads": [], "listening_ports": [445, 3389]}, "Azure Files + Azure File Sync"),
        ({"workloads": ["java"]}, "Azure VM (Azure Migrate server migration)"),
    ],
)
def test_targets(kw, target):
    assert recommend(server(**kw)).target == target


def test_idle_server_flagged_for_retirement():
    rec = recommend(server(workloads=[], cpu_utilisation_pct=1, listening_ports=[22]))
    assert rec.strategy == "Retire (review)"


def test_end_of_life_os_is_a_risk():
    rec = recommend(server(os="CentOS Linux", os_version="7"))
    assert any("end of life" in r for r in rec.risks)


# ---------- waves ----------
def test_connected_servers_share_a_wave_and_low_risk_goes_first():
    web = server("web", ip_addresses=["10.0.0.1"], dependencies=["10.0.0.2:1433"], workloads=["iis"])
    db = server("db", ip_addresses=["10.0.0.2"], workloads=["sqlserver"])
    dev = server("dev", environment="dev", ip_addresses=["10.0.0.3"])
    assert dependency_edges([web, db, dev]) == {("db.corp", "web.corp")}
    waves = plan_waves([web, db, dev])
    assert [[s.short_name for s in w] for w in waves] == [["dev"], ["db", "web"]]


def test_unknown_dependencies_are_ignored():
    s = server(dependencies=["192.0.2.10:443"])
    assert dependency_edges([s]) == set()


# ---------- end to end ----------
def test_sample_assessment(tmp_path):
    servers = load_inventory(ROOT / "sample-data" / "inventory")
    assert len(servers) == 11
    report = assess(ROOT / "sample-data" / "inventory", tmp_path)
    text = report.read_text()
    assert "Azure SQL Managed Instance" in text
    assert "Retire (review)" in text
    assert (tmp_path / "assessment.csv").read_text().count("\n") == 12  # header + 11 servers


def test_html_report_lists_every_server(tmp_path, capsys):
    servers = load_inventory(ROOT / "sample-data" / "inventory")
    assert (
        main(["assess", str(ROOT / "sample-data" / "inventory"), "--out", str(tmp_path), "--format", "html"])
        == 0
    )
    assert "assessment.html" in capsys.readouterr().out
    html = (tmp_path / "assessment.html").read_text()
    assert html.startswith("<!DOCTYPE html>") and html.rstrip().endswith("</html>")
    assert "<h2>Strategy mix</h2>" in html
    assert 'id="wave-1"' in html
    for s in servers:
        assert f"<td>{s.short_name}</td>" in html
    assert (tmp_path / "assessment.csv").exists()
    assert not (tmp_path / "assessment.md").exists()


def test_html_report_escapes_inventory_values(tmp_path):
    from migtool.report import write_html

    s = server("<script>", workloads=["java"])
    write_html([(1, s, recommend(s), size_server(s, SKUS))], tmp_path / "r.html")
    html = (tmp_path / "r.html").read_text()
    assert "<script>" not in html and "&lt;script&gt;" in html


def test_empty_inventory_is_an_error(tmp_path):
    with pytest.raises(ValueError):
        load_inventory(tmp_path)
