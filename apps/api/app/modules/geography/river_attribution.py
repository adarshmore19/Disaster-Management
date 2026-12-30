"""Topology-grounded river network attribution using HydroRIVERS DAG and CWC anchors."""

from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.geography import MonitoringStation, RiverSegment

# Verified HydroRIVERS anchor attributes grounded by INDOFLOODS/CWC station records.
ANCHOR_STATIONS: dict[str, dict[str, Any]] = {
    "INDOFLOODS-gauge-609": {
        "river_system": "Wardha",
        "expected_catchment_sq_km": 46020.0,
        "max_snap_distance_m": 1500.0,
    },
    "INDOFLOODS-gauge-571": {
        "river_system": "Wainganga",
        "expected_catchment_sq_km": 35520.0,
        "max_snap_distance_m": 1500.0,
    },
}


@dataclass(frozen=True)
class RiverNode:
    """Lightweight topological representation of a HydroRIVERS segment."""

    source_river_id: str
    next_down_id: str | None
    main_river_id: str | None
    river_order: int | None
    catchment_sq_km: float | None


@dataclass(frozen=True)
class AttributionDecision:
    """Defensible river-system attribution outcome with explicit uncertainty."""

    source_river_id: str
    name: str | None
    river_system: str | None
    river_role: str
    attribution_confidence: str
    attribution_method: str | None
    attribution_provenance: str | None


def _trace_downstream(
    start_id: str,
    nodes_by_id: dict[str, RiverNode],
) -> list[str]:
    path: list[str] = []
    seen: set[str] = set()
    cur: str | None = start_id
    while cur and cur in nodes_by_id and cur not in seen:
        seen.add(cur)
        path.append(cur)
        nxt = nodes_by_id[cur].next_down_id
        cur = nxt if nxt and nxt != "0" else None
    return path


def _trace_dominant_upstream_mainstem(
    start_id: str,
    nodes_by_id: dict[str, RiverNode],
    upstream_adj: dict[str, list[str]],
) -> list[str]:
    """Walk upstream selecting only unambiguous dominant-catchment mainstem predecessors."""
    mainstem_ids: list[str] = []
    seen: set[str] = {start_id}
    cur = start_id
    while True:
        parents = [p for p in upstream_adj.get(cur, []) if p not in seen and p in nodes_by_id]
        if not parents:
            break
        cur_node = nodes_by_id[cur]
        cur_area = cur_node.catchment_sq_km or 0.0
        ranked = sorted(
            parents,
            key=lambda pid: (
                nodes_by_id[pid].catchment_sq_km or 0.0,
                nodes_by_id[pid].river_order or 0,
            ),
            reverse=True,
        )
        best_id = ranked[0]
        best_area = nodes_by_id[best_id].catchment_sq_km or 0.0
        second_area = (
            (nodes_by_id[ranked[1]].catchment_sq_km or 0.0) if len(ranked) > 1 else 0.0
        )

        # Require single parent OR dominant trunk (>= 45% of downstream area and >1.5x runner-up).
        if len(ranked) == 1 or (
            best_area > 0
            and (cur_area <= 0 or best_area >= 0.45 * cur_area)
            and (second_area == 0 or best_area >= 1.5 * second_area)
        ):
            seen.add(best_id)
            mainstem_ids.append(best_id)
            cur = best_id
        else:
            break
    return mainstem_ids


def attribute_river_network(
    nodes: list[RiverNode],
    *,
    wardha_anchor_id: str | None,
    wainganga_anchor_id: str | None,
    wardha_snap_dist_m: float | None = None,
    wainganga_snap_dist_m: float | None = None,
) -> dict[str, AttributionDecision]:
    """Assign river_system/role using HydroRIVERS DAG + verified station anchors only.

    - Mainstem segments along verified downstream/dominant-upstream paths receive
      `river_role="mainstem"` and `name=<River System>`.
    - Tributary segments topologically draining into an attributed mainstem receive
      `river_system` and `river_role="tributary"`, while keeping `name=None` because
      HydroRIVERS v1.0 does not carry tributary names (e.g., Erai cannot be inferred safely).
    - Segments disconnected from verified mainstems remain `unclassified` (`river_system=None`).
    """
    nodes_by_id = {n.source_river_id: n for n in nodes}
    upstream_adj: dict[str, list[str]] = defaultdict(list)
    for node in nodes:
        if node.next_down_id and node.next_down_id in nodes_by_id:
            upstream_adj[node.next_down_id].append(node.source_river_id)

    decisions: dict[str, AttributionDecision] = {}
    mainstem_system: dict[str, str] = {}
    provenance_notes: dict[str, str] = {}

    wardha_path = (
        _trace_downstream(wardha_anchor_id, nodes_by_id)
        if wardha_anchor_id and wardha_anchor_id in nodes_by_id
        else []
    )
    wainganga_path = (
        _trace_downstream(wainganga_anchor_id, nodes_by_id)
        if wainganga_anchor_id and wainganga_anchor_id in nodes_by_id
        else []
    )

    wainganga_set = set(wainganga_path)
    confluence_id: str | None = next((rid for rid in wardha_path if rid in wainganga_set), None)

    wardha_note = (
        "Downstream/upstream HydroRIVERS DAG anchored at verified CWC station Bamni "
        f"(INDOFLOODS-gauge-609 -> HYRIV_ID={wardha_anchor_id}"
        + (f", snap={wardha_snap_dist_m:.1f}m" if wardha_snap_dist_m is not None else "")
        + ")."
    )
    wainganga_note = (
        "Downstream/upstream HydroRIVERS DAG anchored at verified CWC station Pauni "
        f"(INDOFLOODS-gauge-571 -> HYRIV_ID={wainganga_anchor_id}"
        + (f", snap={wainganga_snap_dist_m:.1f}m" if wainganga_snap_dist_m is not None else "")
        + ")."
    )
    pranhita_note = (
        "Wardha-Wainganga topological confluence segment and downstream mainstem "
        f"(HYRIV_ID={confluence_id}; Bamni {wardha_anchor_id} + Pauni {wainganga_anchor_id})."
    )

    if wardha_anchor_id and wardha_anchor_id in nodes_by_id:
        for rid in wardha_path:
            if rid == confluence_id:
                break
            mainstem_system[rid] = "Wardha"
            provenance_notes[rid] = wardha_note
        for rid in _trace_dominant_upstream_mainstem(wardha_anchor_id, nodes_by_id, upstream_adj):
            mainstem_system[rid] = "Wardha"
            provenance_notes[rid] = wardha_note

    if wainganga_anchor_id and wainganga_anchor_id in nodes_by_id:
        for rid in wainganga_path:
            if rid == confluence_id:
                break
            mainstem_system[rid] = "Wainganga"
            provenance_notes[rid] = wainganga_note
        up_wainganga = _trace_dominant_upstream_mainstem(
            wainganga_anchor_id, nodes_by_id, upstream_adj
        )
        for rid in up_wainganga:
            mainstem_system[rid] = "Wainganga"
            provenance_notes[rid] = wainganga_note

    if confluence_id is not None:
        for rid in _trace_downstream(confluence_id, nodes_by_id):
            mainstem_system[rid] = "Pranhita"
            provenance_notes[rid] = pranhita_note

    for rid, sys_name in mainstem_system.items():
        decisions[rid] = AttributionDecision(
            source_river_id=rid,
            name=sys_name,
            river_system=sys_name,
            river_role="mainstem",
            attribution_confidence="verified_anchor_topology",
            attribution_method="cwc_anchor_dag_trace",
            attribution_provenance=provenance_notes[rid],
        )

    # Reverse-BFS upstream from attributed mainstems to classify hydrological tributaries.
    queue: deque[tuple[str, str, str]] = deque()
    for main_rid, sys_name in mainstem_system.items():
        for up_rid in upstream_adj.get(main_rid, []):
            if up_rid not in mainstem_system:
                queue.append((up_rid, sys_name, main_rid))

    while queue:
        cur_rid, sys_name, root_main_rid = queue.popleft()
        if cur_rid in decisions:
            continue
        decisions[cur_rid] = AttributionDecision(
            source_river_id=cur_rid,
            # Keep name NULL for unnamed tributaries (no proximity/guessing for Erai etc.).
            name=None,
            river_system=sys_name,
            river_role="tributary",
            attribution_confidence="hydrorivers_connectivity",
            attribution_method="hydrorivers_next_down_bfs",
            attribution_provenance=(
                f"Drains via HydroRIVERS NEXT_DOWN connectivity into {sys_name} mainstem "
                f"(junction HYRIV_ID={root_main_rid}); tributary name absent in HydroRIVERS v1.0."
            ),
        )
        for next_up in upstream_adj.get(cur_rid, []):
            if next_up not in decisions:
                queue.append((next_up, sys_name, root_main_rid))

    # Leave all remaining disconnected segments explicitly unclassified.
    for node in nodes:
        if node.source_river_id not in decisions:
            decisions[node.source_river_id] = AttributionDecision(
                source_river_id=node.source_river_id,
                name=None,
                river_system=None,
                river_role="unclassified",
                attribution_confidence="unclassified",
                attribution_method=None,
                attribution_provenance=(
                    "No topological path to verified Wardha/Wainganga/Pranhita mainstem segments "
                    "within imported graph; kept unclassified."
                ),
            )

    return decisions


def resolve_anchor_segments_in_db(
    session: Session,
) -> dict[str, tuple[str, float]]:
    """Snap verified CWC stations in PostGIS to HydroRIVERS segments within tolerance."""
    from geoalchemy2.functions import ST_Distance

    resolved: dict[str, tuple[str, float]] = {}
    for station_code, spec in ANCHOR_STATIONS.items():
        station = session.scalar(
            select(MonitoringStation).where(MonitoringStation.station_code == station_code)
        )
        if station is None or station.geom is None:
            continue

        min_area = float(spec["expected_catchment_sq_km"]) * 0.5
        stmt = (
            select(
                RiverSegment.source_river_id,
                ST_Distance(RiverSegment.geom, station.geom).label("dist_m"),
            )
            .where(RiverSegment.catchment_sq_km >= min_area)
            .order_by(ST_Distance(RiverSegment.geom, station.geom).asc())
            .limit(1)
        )
        row = session.execute(stmt).first()
        if row is not None and float(row.dist_m) <= float(spec["max_snap_distance_m"]):
            resolved[str(spec["river_system"])] = (str(row.source_river_id), float(row.dist_m))
    return resolved


def run_river_attribution_in_db(session: Session) -> dict[str, int]:
    """Compute topological river attribution across all river_segments in PostGIS."""
    anchors = resolve_anchor_segments_in_db(session)
    wardha_anchor = anchors.get("Wardha")
    wainganga_anchor = anchors.get("Wainganga")

    segments = list(session.scalars(select(RiverSegment)).all())
    nodes = [
        RiverNode(
            source_river_id=seg.source_river_id,
            next_down_id=seg.next_down_id,
            main_river_id=seg.main_river_id,
            river_order=seg.river_order,
            catchment_sq_km=seg.catchment_sq_km,
        )
        for seg in segments
    ]
    decisions = attribute_river_network(
        nodes,
        wardha_anchor_id=wardha_anchor[0] if wardha_anchor else None,
        wainganga_anchor_id=wainganga_anchor[0] if wainganga_anchor else None,
        wardha_snap_dist_m=wardha_anchor[1] if wardha_anchor else None,
        wainganga_snap_dist_m=wainganga_anchor[1] if wainganga_anchor else None,
    )

    counts: dict[str, int] = {
        "total_segments": len(segments),
        "mainstem": 0,
        "tributary": 0,
        "unclassified": 0,
        "wardha": 0,
        "wainganga": 0,
        "pranhita": 0,
    }
    for seg in segments:
        dec = decisions[seg.source_river_id]
        seg.name = dec.name
        seg.river_system = dec.river_system
        seg.river_role = dec.river_role
        seg.attribution_confidence = dec.attribution_confidence
        seg.attribution_method = dec.attribution_method
        seg.attribution_provenance = dec.attribution_provenance
        counts[dec.river_role] = counts.get(dec.river_role, 0) + 1
        if dec.river_system:
            key = dec.river_system.lower()
            counts[key] = counts.get(key, 0) + 1

    session.commit()
    return counts


def trace_upstream_basin(
    nodes: list[RiverNode],
    anchor_ids: list[str],
    max_hops: int | None = None,
) -> tuple[dict[str, list[str]], str]:
    """Trace upstream river segments for anchor IDs via Rust petgraph or Python fallback."""
    try:
        import sentinelai_river_network_kernel as river_kernel

        edges = [
            (
                n.source_river_id,
                n.next_down_id if n.next_down_id and n.next_down_id != "0" else None,
                1.0,
                float(n.catchment_sq_km or 0.0),
                int(n.river_order or 0),
            )
            for n in nodes
        ]
        results = river_kernel.py_trace_upstream(edges, anchor_ids, max_hops)
        return {r.anchor_id: list(r.upstream_segment_ids) for r in results}, "rust"
    except ImportError:
        upstream_adj: dict[str, list[str]] = defaultdict(list)
        node_ids = {n.source_river_id for n in nodes}
        for n in nodes:
            if n.next_down_id and n.next_down_id in node_ids:
                upstream_adj[n.next_down_id].append(n.source_river_id)
        out: dict[str, list[str]] = {}
        for anchor in anchor_ids:
            visited: set[str] = set()
            q: deque[tuple[str, int]] = deque([(anchor, 0)])
            collected: list[str] = []
            while q:
                cur, depth = q.popleft()
                if max_hops is not None and depth >= max_hops:
                    continue
                for parent in upstream_adj.get(cur, []):
                    if parent not in visited:
                        visited.add(parent)
                        collected.append(parent)
                        q.append((parent, depth + 1))
            out[anchor] = collected
        return out, "python"
