"""Group servers that talk to each other into migration waves."""

from __future__ import annotations

from migtool.inventory import Server


def dependency_edges(servers: list[Server]) -> set[tuple[str, str]]:
    """Edges between servers in scope, resolved from observed IP:port connections."""
    by_ip = {ip: s.hostname for s in servers for ip in s.ip_addresses}
    by_name = {s.short_name: s.hostname for s in servers} | {s.hostname: s.hostname for s in servers}
    edges = set()
    for server in servers:
        for dep in server.dependencies:
            host = dep.rpartition(":")[0]
            target = by_ip.get(host) or by_name.get(host) or by_name.get(host.split(".")[0])
            if target and target != server.hostname:
                edges.add(tuple(sorted((server.hostname, target))))
    return edges


def plan_waves(servers: list[Server]) -> list[list[Server]]:
    """Connected servers must move together (same wave) to avoid cross-site latency.

    Waves are ordered lowest risk first: no databases, then fewest servers.
    """
    parent = {s.hostname: s.hostname for s in servers}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b in dependency_edges(servers):
        parent[find(a)] = find(b)

    groups: dict[str, list[Server]] = {}
    for server in servers:
        groups.setdefault(find(server.hostname), []).append(server)

    def risk(group: list[Server]) -> tuple[int, int, str]:
        prod = any(s.environment == "prod" for s in group)
        has_db = any(s.is_database for s in group)
        return (int(prod) + int(has_db), len(group), min(s.hostname for s in group))

    return [sorted(g, key=lambda s: s.hostname) for g in sorted(groups.values(), key=risk)]
