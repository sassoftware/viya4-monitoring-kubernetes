"""
v4m-mcp: Viya Monitoring MCP server.
 
Exposes a small set of Prometheus-backed tools that an AI assistant can
call to answer common SAS Viya operational questions.
"""
 
import json
import math
import os
import re
import time
from datetime import datetime, timedelta

import requests
from fastmcp import FastMCP
from prometheus_api_client import PrometheusConnect
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware

from rag import DocIndex  # documentation retrieval engine

mcp = FastMCP("v4m-mcp")

# In-cluster identity. The pod's projected ServiceAccount token is used both
# for the Kubernetes API (pod events/logs, see _k8s_get) and to authenticate to
# Prometheus.
_K8S_API = "https://kubernetes.default.svc"
_K8S_TOKEN_PATH = "/var/run/secrets/kubernetes.io/serviceaccount/token"
_K8S_CA_PATH = "/var/run/secrets/kubernetes.io/serviceaccount/ca.crt"


class _ServiceAccountTokenAuth(requests.auth.AuthBase):
    """Attach the pod's current ServiceAccount token as a bearer token."""

    def __call__(self, request):
        try:
            with open(_K8S_TOKEN_PATH) as f:
                request.headers["Authorization"] = f"Bearer {f.read().strip()}"
        except OSError:
            pass  # not running in a pod; send the request unauthenticated
        return request


# Prometheus is fronted by a kube-rbac-proxy sidecar (RBAC_PROXY_ENABLE=true,
# the default): every request must carry a bearer token for a subject granted
# "get" on services/v4m-prometheus (ai/k8s/rbac.yaml). 
prom = PrometheusConnect(
    url=os.getenv(
        "PROMETHEUS_URL",
        "https://v4m-prometheus.monitoring.svc:9090",
    ),
    disable_ssl=True,
)
# Session-level auth applies to the library's own calls and to the direct
# prom._session.get() used for the targets API.
prom._session.auth = _ServiceAccountTokenAuth()

# Documentation index — built lazily so a docs/embeddings problem can never
# take down the Prometheus tools. The first search_docs() call builds it (or
# loads the on-disk cache); later calls are instant.
_docs_index = None
 
 
def _docs():
    global _docs_index
    if _docs_index is None:
        _docs_index = DocIndex.from_env()
    return _docs_index
 
 
# Helpers
 
def _safe_float(value, default: float = 0.0) -> float:
    """Convert a Prometheus value to float, treating NaN as `default`."""
    try:
        v = float(value)
    except (TypeError, ValueError):
        return default
    return default if math.isnan(v) else v
 
 
def duration_seconds(seconds: int) -> str:
    if seconds < 60:
        return f"{seconds}s"
    if seconds < 3600:
        return f"{seconds // 60}m"
    if seconds < 86400:
        return f"{seconds // 3600}h{(seconds % 3600) // 60}m"
    return f"{seconds // 86400}d{(seconds % 86400) // 3600}h"
 
 
def _worst_severity(issues: list) -> str:
    severities = {i.get("severity") for i in issues}
    if "critical" in severities:
        return "critical"
    if "warning" in severities:
        return "warning"
    return "healthy"
 
 
# Tool 1: cluster_health (existing — kept for compatibility)
 
@mcp.tool()
def cluster_health() -> dict:
    """Is the cluster overall healthy?
 
    Question: "How is the cluster doing?" / "Is everything up?"
 
    Scrapes target status, node readiness, and pods
    in CrashLoopBackOff. Use as a first triage tool. For deeper signals
    call `firing_alerts'.
    """
    issues = []
 
    up = prom.custom_query(query="up")
    down_targets = [t for t in up if t["value"][1] == "0"]
 
    ready_nodes = prom.custom_query(
        query='kube_node_status_condition{condition="Ready",status="true"}'
    )
 
    crashloops = prom.custom_query(
        query='kube_pod_container_status_waiting_reason{reason="CrashLoopBackOff"} == 1'
    )
 
    for target in down_targets:
        m = target["metric"]
        issues.append({
            "type": "target_down",
            "severity": "warning",
            "message": f"Scrape target down: {m.get('job')} ({m.get('instance')})",
            "details": {"job": m.get("job"), "instance": m.get("instance")},
        })
 
    for pod in crashloops:
        m = pod["metric"]
        issues.append({
            "type": "crashloop",
            "severity": "critical",
            "message": f"Pod {m.get('namespace')}/{m.get('pod')} is in CrashLoopBackOff",
            "details": {
                "namespace": m.get("namespace"),
                "pod": m.get("pod"),
                "container": m.get("container"),
            },
        })
 
    return {
        "status": _worst_severity(issues) if issues else "healthy",
        "summary": {
            "healthy_targets": len(up) - len(down_targets),
            "down_targets": len(down_targets),
            "ready_nodes": len(ready_nodes),
            "crashloop_pods": len(crashloops),
        },
        "issues": issues,
    }
 
 
# Tool 2: firing_alerts

@mcp.tool()
def firing_alerts() -> dict:
    """What alerts are currently firing?
  
    Returns the set of Prometheus alerts currently in the `firing` state
    (past their `for:` window), grouped by severity. Call this when the user asks
    what is broken, what alerts are active, or what needs attention.
    """
    # `ALERTS` is auto-generated by Prometheus for every alerting rule.
    # `alertstate="firing"` excludes alerts still inside their `for:` window.
    firing = prom.custom_query(query='ALERTS{alertstate="firing"}')
 
    # `ALERTS_FOR_STATE` records when each alert entered its current state,
    # which lets us compute "firing for: 12m".
    state_starts = prom.custom_query(query="ALERTS_FOR_STATE")
 
    now = time.time()
    start_by_key = {}
    for s in state_starts:
        key = tuple(sorted(
            (k, v) for k, v in s["metric"].items()
            if k not in ("__name__", "alertstate")
        ))
        start_by_key[key] = _safe_float(s["value"][1])
 
    issues = []
    sev_counts = {"critical": 0, "warning": 0, "info": 0, "other": 0}
 
    for alert in firing:
        labels = alert["metric"]
        alertname = labels.get("alertname", "Unknown")
        severity = labels.get("severity", "other").lower()
        if severity not in sev_counts:
            severity = "other"
        sev_counts[severity] += 1
 
        # Compute firing duration if we have a start timestamp.
        key = tuple(sorted(
            (k, v) for k, v in labels.items()
            if k not in ("__name__", "alertstate")
        ))
        firing_for_seconds = None
        if key in start_by_key and start_by_key[key] > 0:
            firing_for_seconds = max(0, int(now - start_by_key[key]))
 
        # Build a human-readable message from the most relevant labels.
        target_parts = []
        if "namespace" in labels:
            target_parts.append(f"ns={labels['namespace']}")
        if "pod" in labels:
            target_parts.append(f"pod={labels['pod']}")
        if "node" in labels and "pod" not in labels:
            target_parts.append(f"node={labels['node']}")
        target_str = f" on {', '.join(target_parts)}" if target_parts else ""
 
        duration_str = (
            f" (firing for {duration_seconds(firing_for_seconds)})"
            if firing_for_seconds is not None else ""
        )
 
        # `severity` is normalized to 'critical' for sort priority 
        sort_priority = {"critical": 0, "warning": 1, "info": 2, "other": 3}[severity]
 
        issues.append({
            "_priority": sort_priority,
            "severity": severity,
            "message": f"{alertname}{target_str}{duration_str}",
            "details": {
                "alertname": alertname,
                "labels": {
                    k: v for k, v in labels.items()
                    if k not in ("__name__", "alertstate")
                },
                "firing_for_seconds": firing_for_seconds,
            },
        })
 
    issues.sort(key=lambda i: i.pop("_priority"))
 
    if sev_counts["critical"]:
        status = "critical"
    elif sev_counts["warning"] or sev_counts["info"] or sev_counts["other"]:
        status = "warning"
    else:
        status = "healthy"
 
    return {
        "status": status,
        "summary": {
            "total_firing": len(issues),
            "critical": sev_counts["critical"],
            "warning": sev_counts["warning"],
            "info": sev_counts["info"],
            "other": sev_counts["other"],
        },
        "issues": issues,
    }
 
 
# Live-metric + no-data-diagnosis tools
#
# These give the agent direct eyes on the data: it can run the exact PromQL a
# panel uses, and when a query comes back empty it can walk the causal chain
# (query -> metric -> label matchers -> scrape targets) instead of guessing.

_METRIC_NAME_RE = re.compile(r"[a-zA-Z_:][a-zA-Z0-9_:]*$")
_LABEL_NAME_RE = re.compile(r"[a-zA-Z_][a-zA-Z0-9_]*$")

_PROMQL_RESERVED = {
    # keywords / modifiers
    "by", "without", "on", "ignoring", "group_left", "group_right",
    "and", "or", "unless", "offset", "bool",
    # common functions (bare tokens followed by '(' are filtered separately;
    # this catches them in edge cases as well)
    "rate", "irate", "increase", "delta", "idelta", "deriv", "predict_linear",
    "sum", "avg", "min", "max", "count", "topk", "bottomk", "quantile",
    "stddev", "stdvar", "count_values", "histogram_quantile",
    "sum_over_time", "avg_over_time", "min_over_time", "max_over_time",
    "count_over_time", "last_over_time", "present_over_time", "quantile_over_time",
    "abs", "absent", "absent_over_time", "ceil", "floor", "round",
    "clamp", "clamp_max", "clamp_min", "changes", "resets", "exp", "ln",
    "log2", "log10", "scalar", "sort", "sort_desc", "sqrt", "time",
    "timestamp", "vector", "label_replace", "label_join",
    "year", "month", "minute", "hour", "day_of_month", "day_of_week",
    "days_in_month",
}


def _parse_window(window: str) -> int:
    """'30m' / '1h' / '2d' -> seconds; falls back to 1h on anything odd."""
    m = re.fullmatch(r"(\d+)([smhdw])", (window or "").strip())
    if not m:
        return 3600
    mult = {"s": 1, "m": 60, "h": 3600, "d": 86400, "w": 604800}[m.group(2)]
    return int(m.group(1)) * mult


def _series_label(metric: dict) -> str:
    name = metric.get("__name__", "")
    labels = ", ".join(
        f"{k}={v}" for k, v in sorted(metric.items()) if k != "__name__"
    )
    text = f"{name}{{{labels}}}" if labels else (name or "{}")
    return text if len(text) <= 160 else text[:160] + "..."


def _downsample(points: list, max_points: int = 20) -> list:
    if len(points) <= max_points:
        return points
    stride = len(points) / max_points
    sampled = [points[int(i * stride)] for i in range(max_points - 1)]
    sampled.append(points[-1])
    return sampled


def _summarize_matrix(series_list: list, max_series: int = 12) -> dict:
    """Reduce a Prometheus range-query result to LLM-sized statistics.

    Self-sizing: per-point samples are included only when there are few
    series; with many series each row is stats-only, sorted by avg descending,
    so a ranking query's full order survives the client's per-result budget.
    """
    include_points = len(series_list) <= 3
    rows = []

    for series in series_list:
        raw = [(int(_safe_float(ts)), _safe_float(v)) for ts, v in series.get("values", [])]
        vals = [v for _, v in raw]
        if not vals:
            continue

        avg = sum(vals) / len(vals)
        quarter = max(1, len(vals) // 4)
        head_avg = sum(vals[:quarter]) / quarter
        tail_avg = sum(vals[-quarter:]) / quarter
        if head_avg == 0 and tail_avg == 0:
            trend = "flat_at_zero"
        elif head_avg == 0:
            trend = "rising"
        else:
            change = (tail_avg - head_avg) / abs(head_avg)
            trend = "rising" if change > 0.15 else "falling" if change < -0.15 else "flat"

        row = {
            "labels": _series_label(series.get("metric", {})),
            "points": len(vals),
            "min": round(min(vals), 4),
            "max": round(max(vals), 4),
            "avg": round(avg, 4),
            "last": round(vals[-1], 4),
            "trend": trend,
        }
        if include_points:
            row["sampled_values"] = [[ts, round(v, 4)] for ts, v in _downsample(raw)]
        rows.append(row)

    rows.sort(key=lambda r: -abs(r["avg"]))
    summary = {"series_count": len(series_list), "series": rows[:max_series]}
    if not include_points and rows:
        summary["note"] = "stats only (sorted by avg, highest first); per-point samples omitted with this many series"
    if len(rows) > max_series:
        summary["truncated"] = (
            f"showing top {max_series} of {len(rows)} series by avg; "
            "aggregate (sum/avg/topk) in the query to see the rest"
        )
    return summary


def _count_query(query: str) -> int:
    """Evaluate a count(...) query; -1 signals the query itself errored."""
    try:
        result = prom.custom_query(query=query)
    except Exception:
        return -1
    if not result:
        return 0
    return int(_safe_float(result[0]["value"][1]))


def _extract_selectors(expr: str) -> list:
    """Pull (metric, [matchers]) pairs out of a PromQL expression.

    Heuristic, not a full parser: handles metric{...} selectors and bare
    metric names; a comma inside a label VALUE will split a matcher wrongly.
    """
    selectors = []
    braced_names = set()

    for m in re.finditer(r"([a-zA-Z_:][a-zA-Z0-9_:]*)\s*\{([^}]*)\}", expr):
        name = m.group(1)
        if name.lower() in _PROMQL_RESERVED:
            continue
        braced_names.add(name)
        matchers = [x.strip() for x in m.group(2).split(",") if x.strip()]
        selectors.append({"metric": name, "matchers": matchers})

    for m in re.finditer(r"[a-zA-Z_:][a-zA-Z0-9_:]*", expr):
        token = m.group(0)
        if token in braced_names or token.lower() in _PROMQL_RESERVED:
            continue
        rest = expr[m.end():]
        if re.match(r"\s*[({]", rest):  # function call or already-handled selector
            continue
        if not _METRIC_NAME_RE.fullmatch(token) or token.isdigit():
            continue
        if any(s["metric"] == token for s in selectors):
            continue
        selectors.append({"metric": token, "matchers": []})

    return selectors[:3]


@mcp.tool()
def query_prometheus(expr: str, window: str = "1h") -> dict:
    """Run a PromQL query and return a compact statistical summary of the live data.

    Use this to READ THE ACTUAL METRIC DATA — e.g. run a dashboard panel's own
    query to see what the user is looking at, check a metric's current value,
    or examine behavior over time. Returns per-series min/max/avg/last, a
    trend direction, and ~20 downsampled points per series.

    Args:
        expr: A PromQL expression, e.g.
            'sum(rate(container_cpu_usage_seconds_total{namespace="viya"}[5m]))'.
        window: Lookback range such as '30m', '1h', '6h', '1d' (default '1h').
    """
    seconds = _parse_window(window)
    end = datetime.now()
    start = end - timedelta(seconds=seconds)
    step = max(15, seconds // 100)

    try:
        result = prom.custom_query_range(
            query=expr, start_time=start, end_time=end, step=str(step)
        )
    except Exception as exc:
        return {
            "expr": expr,
            "error": f"Query failed to evaluate: {exc}",
            "hint": "Check the PromQL syntax; if the syntax is valid, call explain_empty_query.",
        }

    summary = _summarize_matrix(result)
    summary["expr"] = expr
    summary["window"] = window
    if summary["series_count"] == 0:
        summary["note"] = (
            "The query evaluated successfully but returned no series over the "
            "window. Call explain_empty_query to find out why."
        )
    return summary


@mcp.tool()
def check_metric_exists(metric: str) -> dict:
    """Check whether a metric exists in Prometheus now, and when it was last seen.

    Use when a panel or query shows no data and you need to know if the
    underlying metric is present at all, recently disappeared, or was never
    scraped (wrong name, exporter missing).

    Args:
        metric: A bare metric name, e.g. 'kube_pod_status_phase'.
    """
    if not _METRIC_NAME_RE.fullmatch(metric):
        return {"error": f"'{metric}' is not a valid Prometheus metric name."}

    now_count = _count_query(f"count({metric})")
    day_count = _count_query(f"count(count_over_time({metric}[1d]))")
    week_count = _count_query(f"count(count_over_time({metric}[7d]))")

    if now_count > 0:
        verdict = "present"
    elif day_count > 0:
        verdict = "disappeared_recently (existed within the last 24h)"
    elif week_count > 0:
        verdict = "stale (last seen more than 24h ago, within 7d)"
    else:
        verdict = "absent (not seen in 7d — wrong metric name, or its exporter was never scraped)"

    return {
        "metric": metric,
        "series_now": now_count,
        "series_seen_last_24h": day_count,
        "series_seen_last_7d": week_count,
        "verdict": verdict,
    }


@mcp.tool()
def list_failing_targets() -> dict:
    """List Prometheus scrape targets that are not healthy, with their last error.

    Use to check the COLLECTION layer: when a metric is missing or stale, a
    down exporter/scrape target is a common root cause. Pair with the pod
    diagnostics tools to see whether the exporter's pod itself is unhealthy.
    """
    try:
        resp = prom._session.get(
            f"{prom.url}/api/v1/targets",
            params={"state": "active"},
            verify=False,
            timeout=15,
        )
        targets = resp.json()["data"]["activeTargets"]
    except Exception as exc:
        return {"error": f"Could not read scrape targets: {exc}"}

    failing = [t for t in targets if t.get("health") != "up"]
    return {
        "active_targets": len(targets),
        "down_targets": len(failing),
        "failing": [
            {
                "job": t.get("labels", {}).get("job"),
                "instance": t.get("labels", {}).get("instance"),
                "health": t.get("health"),
                "last_error": (t.get("lastError") or "")[:300],
                "last_scrape": t.get("lastScrape"),
            }
            for t in failing[:25]
        ],
    }


@mcp.tool()
def explain_empty_query(expr: str) -> dict:
    """Diagnose WHY a PromQL query returns no data.

    Decomposes the query into its metric selectors, then checks each layer:
    does the metric exist at all, did it exist recently, and which individual
    label matcher eliminates every series. Use whenever a panel shows
    "No data" or query_prometheus reports zero series.

    Args:
        expr: The PromQL expression that is returning nothing.
    """
    try:
        current = prom.custom_query(query=expr)
    except Exception as exc:
        return {
            "verdict": "query_error",
            "error": str(exc),
            "explanation": "The query fails to evaluate — a syntax or type error, not missing data.",
        }

    if current:
        return {
            "verdict": "has_data",
            "series_now": len(current),
            "explanation": (
                "The query returns data right now. If a panel is empty, suspect the "
                "panel's time range, datasource, or a dashboard variable instead."
            ),
        }

    selectors = _extract_selectors(expr)
    if not selectors:
        return {
            "verdict": "unknown",
            "explanation": "Could not extract metric selectors from the expression; inspect it manually.",
        }

    findings = []
    for sel in selectors:
        name, matchers = sel["metric"], sel["matchers"]
        entry = {"metric": name}

        base_count = _count_query(f"count({name})")
        entry["series_without_matchers"] = base_count

        if base_count <= 0:
            week_count = _count_query(f"count(count_over_time({name}[7d]))")
            entry["series_seen_last_7d"] = week_count
            entry["finding"] = (
                "metric existed within the last 7d but has no series now — its exporter "
                "likely stopped; check list_failing_targets"
                if week_count > 0
                else "metric not seen in 7d — wrong metric name, or its exporter is not scraped at all"
            )
            findings.append(entry)
            continue

        dead_matchers = []
        for matcher in matchers[:8]:
            if _count_query(f"count({name}{{{matcher}}})") == 0:
                dead_matchers.append(matcher)

        if dead_matchers:
            entry["matchers_matching_nothing"] = dead_matchers
            label = re.split(r"!?=~?", dead_matchers[0])[0].strip()
            if _LABEL_NAME_RE.fullmatch(label):
                try:
                    grouped = prom.custom_query(query=f"count by ({label}) ({name})")
                    entry[f"actual_{label}_values"] = sorted(
                        {g["metric"].get(label, "(none)") for g in grouped}
                    )[:10]
                except Exception:
                    pass
            entry["finding"] = (
                f"metric exists ({base_count} series) but these matchers match nothing: "
                f"{dead_matchers} — compare with the actual label values"
            )
        else:
            entry["finding"] = (
                "metric and every individual matcher match series, so the empty result "
                "comes from the matcher COMBINATION, a range function over too little "
                "data, or vector matching between series that share no labels"
            )
        findings.append(entry)

    return {
        "verdict": "diagnosed",
        "expr": expr,
        "findings": findings,
        "note": "Selector analysis is heuristic; a comma inside a label value can confuse it.",
    }


_NAMESPACE_RE = re.compile(r"[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?$")


def _label_selector(*matchers: str) -> str:
    parts = [m for m in matchers if m]
    return "{" + ",".join(parts) + "}" if parts else ""


@mcp.tool()
def recent_changes(namespace: str = "", window: str = "1h") -> dict:
    """What changed in the cluster recently: restarts, new pods, rollouts, OOM kills.

    Use to answer "what changed?" or "did a deploy cause this?" — correlate a
    metric anomaly with cluster changes in the same window. Call it with the
    window in which the anomaly started (e.g. the spike began 30 minutes ago
    -> window='45m').

    Args:
        namespace: Restrict to one namespace (default: all namespaces).
        window: How far back to look, e.g. '30m', '1h', '6h' (default '1h').
    """
    if namespace and not _NAMESPACE_RE.fullmatch(namespace):
        return {"error": f"'{namespace}' is not a valid namespace name."}

    seconds = _parse_window(window)
    now = time.time()
    cutoff = now - seconds
    ns_matcher = f'namespace="{namespace}"' if namespace else ""

    changes = {"window": window, "namespace": namespace or "(all)"}

    # Container restarts within the window.
    try:
        restarts = prom.custom_query(
            query=(
                "increase(kube_pod_container_status_restarts_total"
                + _label_selector(ns_matcher)
                + f"[{window}]) > 0"
            )
        )
        changes["container_restarts"] = [
            {
                "namespace": r["metric"].get("namespace"),
                "pod": r["metric"].get("pod"),
                "container": r["metric"].get("container"),
                "restarts": int(round(_safe_float(r["value"][1]))),
            }
            for r in restarts[:15]
        ]
    except Exception as exc:
        changes["container_restarts"] = f"query failed: {exc}"

    # Pods created within the window.
    try:
        created = prom.custom_query(query="kube_pod_created" + _label_selector(ns_matcher))
        new_pods = sorted(
            (
                {
                    "namespace": r["metric"].get("namespace"),
                    "pod": r["metric"].get("pod"),
                    "created_seconds_ago": int(now - _safe_float(r["value"][1])),
                }
                for r in created
                if _safe_float(r["value"][1]) >= cutoff
            ),
            key=lambda p: p["created_seconds_ago"],
        )
        changes["new_pods"] = new_pods[:15]
    except Exception as exc:
        changes["new_pods"] = f"query failed: {exc}"

    # New ReplicaSets = deployment rollouts (RS name minus its hash suffix
    # approximates the Deployment name).
    try:
        replicasets = prom.custom_query(
            query="kube_replicaset_created" + _label_selector(ns_matcher)
        )
        rollouts = sorted(
            (
                {
                    "namespace": r["metric"].get("namespace"),
                    "replicaset": r["metric"].get("replicaset"),
                    "deployment": (r["metric"].get("replicaset") or "").rsplit("-", 1)[0],
                    "created_seconds_ago": int(now - _safe_float(r["value"][1])),
                }
                for r in replicasets
                if _safe_float(r["value"][1]) >= cutoff
            ),
            key=lambda p: p["created_seconds_ago"],
        )
        changes["rollouts"] = rollouts[:15]
    except Exception as exc:
        changes["rollouts"] = f"query failed: {exc}"

    # Containers whose last termination was an OOM kill.
    try:
        oom = prom.custom_query(
            query=(
                "kube_pod_container_status_last_terminated_reason"
                + _label_selector('reason="OOMKilled"', ns_matcher)
                + " == 1"
            )
        )
        changes["oom_killed_containers"] = [
            {
                "namespace": r["metric"].get("namespace"),
                "pod": r["metric"].get("pod"),
                "container": r["metric"].get("container"),
            }
            for r in oom[:15]
        ]
    except Exception as exc:
        changes["oom_killed_containers"] = f"query failed: {exc}"

    def _count(value) -> int:
        return len(value) if isinstance(value, list) else 0

    total = sum(
        _count(changes.get(k))
        for k in ("container_restarts", "new_pods", "rollouts", "oom_killed_containers")
    )
    changes["summary"] = (
        f"{total} change(s) detected in the last {window}"
        if total
        else f"No restarts, new pods, rollouts, or OOM kills detected in the last {window}."
    )
    return changes


# Log search against the V4M logging stack (OpenSearch). Metrics say THAT
# something is wrong; logs say WHY — this closes the investigation loop.

OPENSEARCH_URL = os.getenv("OPENSEARCH_URL", "https://v4m-search.logging.svc:9200")
OPENSEARCH_USER = os.getenv("OPENSEARCH_USER", "admin")
OPENSEARCH_PASSWORD = os.getenv("OPENSEARCH_PASSWORD", "admin")
OPENSEARCH_INDEX = os.getenv("OPENSEARCH_INDEX", "viya_logs-*")


@mcp.tool()
def search_logs(
    query: str = "",
    namespace: str = "",
    pod: str = "",
    level: str = "",
    window: str = "1h",
    max_lines: int = 20,
) -> dict:
    """Search the cluster's log store (OpenSearch) and summarize what it finds.

    Use AFTER metrics show something is wrong, to find out WHY: error lines
    from a crash-looping pod, messages around a spike, what a component logged
    before restarting. Returns level counts plus the most recent matching
    lines (newest first).

    Args:
        query: Free-text search over log messages, e.g. 'error' or
            'connection refused' (empty = all messages).
        namespace: Restrict to one namespace.
        pod: Restrict to pods whose name starts with this (e.g. a workload
            name from list_pods matches all its pods).
        level: Restrict to one log level, e.g. 'ERROR' or 'WARN'.
        window: How far back to search, e.g. '15m', '1h', '1d' (default '1h').
        max_lines: How many log lines to return (default 20, max 50).
    """
    seconds = _parse_window(window)
    filters = [{"range": {"@timestamp": {"gte": f"now-{seconds}s"}}}]
    if namespace:
        if not _NAMESPACE_RE.fullmatch(namespace):
            return {"error": f"'{namespace}' is not a valid namespace name."}
        filters.append({"term": {"kube.namespace": namespace}})
    if pod:
        filters.append({"wildcard": {"kube.pod": {"value": pod + "*"}}})
    if level:
        # Mapping-proof: matches whether `level` is keyword-mapped or text
        # with a .keyword subfield (an unmapped clause simply never matches).
        lv = level.upper()
        filters.append({
            "bool": {
                "should": [{"term": {"level": lv}}, {"term": {"level.keyword": lv}}],
                "minimum_should_match": 1,
            }
        })

    must = []
    if query:
        must.append({"match": {"message": {"query": query, "operator": "and"}}})

    body = {
        "size": max(1, min(int(max_lines), 50)),
        "sort": [{"@timestamp": {"order": "desc", "unmapped_type": "date"}}],
        "query": {"bool": {"filter": filters, "must": must}},
        # .keyword never 400s: on a keyword-mapped `level` the subfield is
        # simply unmapped (empty buckets, harmless), and on text-mapped it is
        # the only aggregatable form. returned_sample_by_level covers the
        # empty-bucket case.
        "aggs": {"levels": {"terms": {"field": "level.keyword", "size": 10}}},
        "_source": ["@timestamp", "level", "kube.namespace", "kube.pod", "kube.container", "message"],
    }

    def _search(request_body: dict):
        return requests.post(
            f"{OPENSEARCH_URL}/{OPENSEARCH_INDEX}/_search",
            json=request_body,
            auth=(OPENSEARCH_USER, OPENSEARCH_PASSWORD),
            verify=False,
            timeout=20,
        )

    try:
        resp = _search(body)
        if resp.status_code == 400:
            # Field mappings vary between logging deployments — e.g. a terms
            # aggregation on a text-mapped `level` is an HTTP 400. Retry once
            # without the aggregation before giving up.
            body.pop("aggs", None)
            resp = _search(body)
        if resp.status_code == 401:
            return {
                "error": "OpenSearch rejected this server's credentials (HTTP 401).",
                "hint": (
                    "The password this server holds is not the logging stack's current one. The "
                    "query is fine and retrying will not help. Fix: an administrator runs "
                    "monitoring/bin/deploy_ai_chatbot.sh --provision-only. Until then, use "
                    "get_pod_logs with problems_only=true on the relevant pods."
                ),
            }
        if resp.status_code >= 400:
            return {
                "error": f"OpenSearch rejected the query (HTTP {resp.status_code}): {resp.text[:400]}",
                "hint": (
                    "The index pattern or field names may not match this cluster's log "
                    "schema. Report the rejection reason above to the user."
                ),
            }
        data = resp.json()
    except Exception as exc:
        return {
            "error": f"Log search failed: {exc}",
            "hint": (
                "The V4M logging stack (OpenSearch) may not be deployed or reachable "
                f"at {OPENSEARCH_URL}. Answer from metrics only and say logs were unavailable."
            ),
        }

    hits = data.get("hits", {})
    total = hits.get("total", {})
    total_count = total.get("value", 0) if isinstance(total, dict) else total
    buckets = data.get("aggregations", {}).get("levels", {}).get("buckets", [])

    lines = []
    for h in hits.get("hits", []):
        src = h.get("_source", {})
        kube = src.get("kube", {}) if isinstance(src.get("kube"), dict) else {}
        entry = {
            "time": src.get("@timestamp"),
            "level": src.get("level"),
            "pod": kube.get("pod") or src.get("kube.pod"),
            "container": kube.get("container") or src.get("kube.container"),
            "message": str(src.get("message", ""))[:220],
        }
        # Omit fields that just repeat the filter — every char counts against
        # the client's per-result budget when there are many lines.
        if not namespace:
            entry["namespace"] = kube.get("namespace") or src.get("kube.namespace")
        if pod and entry.get("container") == entry.get("pod"):
            entry.pop("container", None)
        lines.append(entry)

    sample_by_level: dict = {}
    for line in lines:
        key = line.get("level") or "unknown"
        sample_by_level[key] = sample_by_level.get(key, 0) + 1

    return {
        "window": window,
        "total_matches": total_count,
        "matches_by_level": {b.get("key"): b.get("doc_count") for b in buckets},
        "returned_sample_by_level": sample_by_level,
        "returned_lines": len(lines),
        "lines_newest_first": lines,
        "note": (
            "Narrow with query/namespace/pod/level if total_matches is large."
            if total_count > len(lines)
            else ""
        ),
    }


@mcp.tool()
def list_viya_namespaces() -> dict:
    """Find the namespace(s) where SAS Viya is actually deployed.

    Viya namespaces are customer-named (often opaque, e.g. 'd122472'), so when
    the user says "the Viya namespace", call this FIRST instead of assuming
    namespace="viya": it looks for namespaces running sas-* workloads.
    """
    try:
        result = prom.custom_query(query='count by (namespace) (kube_pod_info{pod=~"sas-.*"})')
    except Exception as exc:
        return {"error": f"Query failed: {exc}"}

    namespaces = sorted(
        (
            {
                "namespace": r["metric"].get("namespace"),
                "sas_pods": int(_safe_float(r["value"][1])),
            }
            for r in result
        ),
        key=lambda n: -n["sas_pods"],
    )
    if not namespaces:
        return {
            "viya_namespaces": [],
            "note": "No namespaces with sas-* pods found — Viya may not be deployed or not scraped.",
        }
    return {
        "viya_namespaces": namespaces[:5],
        "note": "Namespaces currently running sas-* pods, most pods first.",
    }


_POD_PHASES = {"Pending", "Running", "Succeeded", "Failed", "Unknown"}


@mcp.tool()
def list_pods(namespace: str, detail: bool = False, offset: int = 0, phase: str = "") -> dict:
    """List what runs in a namespace: workloads (default) or individual pods.

    Use for "what pods are running in X", "what does each pod do", or
    "which pods are Pending/Failed" (pass phase= to filter — every row carries
    the pod's phase either way). The default workload-grouped view covers
    EVERY pod in the namespace (one row per Deployment/StatefulSet/etc.);
    pair workload names with search_docs to explain each component. Pass
    detail=true for individual pod names, PAGINATED 30 at a time: follow the
    result's next_offset until null to enumerate a large namespace.

    Args:
        namespace: The namespace to list, e.g. 'monitoring' or a Viya
            namespace from list_viya_namespaces.
        detail: false (default) = one row per workload; true = individual
            pods, 30 per page.
        offset: Page start for detail=true (0, 30, 60, ...).
        phase: Optional filter: Pending, Running, Succeeded, Failed, Unknown.
    """
    if not _NAMESPACE_RE.fullmatch(namespace):
        return {"error": f"'{namespace}' is not a valid namespace name."}

    phase = phase.strip().capitalize() if phase else ""
    if phase and phase not in _POD_PHASES:
        return {"error": f"'{phase}' is not a pod phase; valid: {sorted(_POD_PHASES)}."}

    ns = f'namespace="{namespace}"'
    try:
        info = prom.custom_query(query="kube_pod_info" + _label_selector(ns))
        owners = prom.custom_query(query="kube_pod_owner" + _label_selector(ns))
        ready = prom.custom_query(
            query="kube_pod_status_ready" + _label_selector(ns, 'condition="true"')
        )
        restarts = prom.custom_query(
            query="sum by (pod) (kube_pod_container_status_restarts_total" + _label_selector(ns) + ")"
        )
        phases = prom.custom_query(
            query="kube_pod_status_phase" + _label_selector(ns) + " == 1"
        )
    except Exception as exc:
        return {"error": f"Query failed: {exc}"}

    owner_by_pod = {
        r["metric"].get("pod"): (
            r["metric"].get("owner_kind", ""),
            r["metric"].get("owner_name", ""),
        )
        for r in owners
    }
    ready_by_pod = {r["metric"].get("pod"): _safe_float(r["value"][1]) >= 1 for r in ready}
    restarts_by_pod = {
        r["metric"].get("pod"): int(_safe_float(r["value"][1])) for r in restarts
    }
    phase_by_pod = {r["metric"].get("pod"): r["metric"].get("phase") for r in phases}

    pods = []
    for r in info:
        pod = r["metric"].get("pod")
        kind, owner = owner_by_pod.get(pod, ("", ""))
        # A ReplicaSet owner's name minus its hash approximates the Deployment.
        workload = owner.rsplit("-", 1)[0] if kind == "ReplicaSet" and "-" in owner else owner
        pods.append({
            "pod": pod,
            "workload": workload or pod,
            "owner_kind": kind,
            "node": r["metric"].get("node"),
            "phase": phase_by_pod.get(pod, "unknown"),
            "ready": ready_by_pod.get(pod, False),
            "restarts": restarts_by_pod.get(pod, 0),
        })

    if phase:
        pods = [p for p in pods if p["phase"] == phase]
        if not pods:
            return {
                "namespace": namespace,
                "phase_filter": phase,
                "pod_count": 0,
                "pods": [],
                "note": f"No pods in phase {phase} — that phase is currently empty in this namespace.",
            }

    pods.sort(key=lambda p: (p["workload"], p["pod"]))

    if detail:
        page_size = 30
        start = max(0, int(offset))
        end = min(start + page_size, len(pods))
        return {
            "namespace": namespace,
            "pod_count": len(pods),
            "showing": f"pods {start + 1}-{end} of {len(pods)}",
            "pods": pods[start:end],
            "next_offset": end if end < len(pods) else None,
        }

    workloads: dict = {}
    for p in pods:
        entry = workloads.setdefault(
            (p["workload"], p["owner_kind"]),
            {"workload": p["workload"], "kind": p["owner_kind"], "pods": 0, "ready": 0, "restarts": 0},
        )
        entry["pods"] += 1
        entry["ready"] += 1 if p["ready"] else 0
        entry["restarts"] += p["restarts"]

    return {
        "namespace": namespace,
        "pod_count": len(pods),
        "workload_count": len(workloads),
        "workloads": sorted(workloads.values(), key=lambda w: w["workload"]),
        "note": "One row per workload, covering all pods. Call with detail=true for individual pod names.",
    }


_POD_NAME_RE = re.compile(r"[a-z0-9]([a-z0-9.-]{0,251}[a-z0-9])?$")

# In-cluster Kubernetes API access (read-only; see ai/k8s/rbac.yaml). Covers
# what kube-state-metrics cannot: Event messages with exact failure reasons,
# and live container logs. Uses the _K8S_* constants defined at the top.


def _k8s_get(path: str, params: dict = None):
    """GET against the K8s API with the pod's ServiceAccount; (response, error)."""
    try:
        with open(_K8S_TOKEN_PATH) as f:
            token = f.read().strip()
    except OSError:
        return None, "no ServiceAccount token mounted — apply ai/k8s/rbac.yaml and redeploy"
    try:
        resp = requests.get(
            _K8S_API + path,
            params=params or {},
            headers={"Authorization": f"Bearer {token}"},
            verify=_K8S_CA_PATH if os.path.exists(_K8S_CA_PATH) else False,
            timeout=15,
        )
        if resp.status_code == 403:
            return None, "Kubernetes API denied access (403) — the v4m-mcp-server RBAC is missing or incomplete"
        resp.raise_for_status()
        return resp, None
    except Exception as exc:
        return None, str(exc)


def _k8s_events(namespace: str, kind: str, name: str = ""):
    """Events for one object, or for every object of a kind; (events, error).

    Warnings first (they carry the failure reasons), newest first within each.
    """
    selector = f"involvedObject.kind={kind}"
    if name:
        selector = f"involvedObject.name={name}," + selector
    resp, err = _k8s_get(f"/api/v1/namespaces/{namespace}/events", params={"fieldSelector": selector})
    if err:
        return [], err
    items = resp.json().get("items", [])
    items.sort(key=lambda e: e.get("lastTimestamp") or e.get("eventTime") or "", reverse=True)
    items.sort(key=lambda e: 0 if e.get("type") == "Warning" else 1)
    return [
        {
            "object": (e.get("involvedObject") or {}).get("name") or "",
            "type": e.get("type"),
            "reason": e.get("reason"),
            "count": e.get("count"),
            "message": (e.get("message") or "")[:220],
        }
        for e in items
    ], None


_PROBLEM_SCAN_LINES = 5000
_PROBLEM_LEVELS = {"warn", "warning", "error", "severe", "fatal", "critical", "panic"}
# Unstructured lines: level words, key=value levels, klog prefixes, stack traces.
_PROBLEM_TEXT_RE = re.compile(
    r"\b(WARN|WARNING|ERROR|SEVERE|FATAL|CRITICAL|PANIC)\b|level=\"?(warn|error|fatal|panic)"
    r"|^[WEF]\d{4} |Exception\b|Traceback|^panic:"
)


def _parse_log_line(line: str) -> tuple:
    """Split a timestamped container log line into (time, text, is_problem).

    SAS Viya services log JSON whose envelope would use up the line limit before
    the message, so keep only the level, message key, message and any error.
    """
    stamp, _, text = line.partition(" ")
    stamp = stamp[:19] + "Z"
    try:
        entry = json.loads(text) if text.startswith("{") else None
    except ValueError:
        entry = None
    if not isinstance(entry, dict):
        return stamp, text, bool(_PROBLEM_TEXT_RE.search(text))

    level = str(entry.get("level") or "")
    message = entry.get("message") or entry.get("msg") or entry.get("messageParameters")
    if not message:
        return stamp, text, level.lower() in _PROBLEM_LEVELS
    parts = [level.upper(), entry.get("messageKey"), message]
    parts += [entry.get(k) for k in ("error", "exception", "stack_trace")]
    return stamp, " ".join(str(p) for p in parts if p), level.lower() in _PROBLEM_LEVELS


@mcp.tool()
def get_pod_logs(
    namespace: str,
    pod: str,
    container: str = "",
    lines: int = 40,
    previous: bool = False,
    problems_only: bool = False,
) -> dict:
    """Read one pod's container logs directly from Kubernetes (like kubectl logs).

    problems_only=true scans the last 5000 lines and returns just the warnings
    and errors; previous=true reads the pre-crash instance (key evidence for
    CrashLoopBackOff). Needs no log store, so it works when search_logs does
    not. For many pods or long history, use search_logs.

    Args:
        namespace: The pod's namespace.
        pod: The exact pod name.
        container: Container name, required only for multi-container pods
            (describe_pod shows the containers).
        lines: How many trailing lines (default 40, max 60).
        previous: true to read the previous (crashed) container instance.
        problems_only: true to return only warning and error lines.
    """
    if not _NAMESPACE_RE.fullmatch(namespace):
        return {"error": f"'{namespace}' is not a valid namespace name."}
    if not _POD_NAME_RE.fullmatch(pod):
        return {"error": f"'{pod}' is not a valid pod name."}
    if container and not _NAMESPACE_RE.fullmatch(container):
        return {"error": f"'{container}' is not a valid container name."}

    wanted = max(1, min(int(lines), 60))
    params = {"tailLines": _PROBLEM_SCAN_LINES if problems_only else wanted, "timestamps": "true"}
    if container:
        params["container"] = container
    if previous:
        params["previous"] = "true"

    resp, err = _k8s_get(f"/api/v1/namespaces/{namespace}/pods/{pod}/log", params)
    if err:
        return {
            "error": f"Could not read logs: {err}",
            "hint": (
                "A 400 here usually means the container name is required (multi-container "
                "pod) or previous=true was requested for a container that never restarted."
            ),
        }

    # Keep the newest lines that fit the client's per-result budget.
    parsed = [_parse_log_line(line) for line in resp.text.splitlines()]
    matching = [p for p in parsed if p[2]] if problems_only else parsed
    kept, used = [], 0
    for stamp, text, _ in reversed(matching[-wanted:]):
        line = f"{stamp} {text}"
        if len(line) > 300:
            line = line[:297] + "..."
        if used + len(line) > 2000:
            break
        kept.append(line)
        used += len(line)
    kept.reverse()

    return {
        "namespace": namespace,
        "pod": pod,
        "container": container or "(single/default container)",
        "previous_instance": previous,
        # What was read, so "no errors" is never claimed beyond what was searched.
        "lines_read": len(parsed),
        "read_from": parsed[0][0] if parsed else None,
        **({"problem_lines_found": len(matching)} if problems_only else {}),
        "lines_returned": len(kept),
        "log_tail": kept,
    }


@mcp.tool()
def describe_pod(namespace: str, pod: str) -> dict:
    """Deep-dive one pod: phase, WHY it is Pending/waiting (with exact Kubernetes
    Event messages), restarts, exit codes, OOM history.

    Use when the user asks about a SPECIFIC pod — "why is X pending", "is X
    healthy", "analyze pod X". Combines kube-state-metrics signals (phase,
    unschedulable condition, container waiting reasons, restarts, termination
    reasons and exit codes, node, age, owner, resource requests) with the
    pod's recent Kubernetes Events, whose messages carry the precise failure
    reason. Follow up with get_pod_logs (live tail) or search_logs (indexed).

    Args:
        namespace: The pod's namespace.
        pod: The exact pod name, e.g. from list_pods.
    """
    if not _NAMESPACE_RE.fullmatch(namespace):
        return {"error": f"'{namespace}' is not a valid namespace name."}
    if not _POD_NAME_RE.fullmatch(pod):
        return {"error": f"'{pod}' is not a valid pod name."}

    sel = _label_selector(f'namespace="{namespace}"', f'pod="{pod}"')

    def _q(query: str) -> list:
        try:
            return prom.custom_query(query=query)
        except Exception:
            return []

    info = _q("kube_pod_info" + sel)
    if not info:
        recent = _count_query(f"count(count_over_time(kube_pod_info{sel}[1d]))")
        return {
            "namespace": namespace,
            "pod": pod,
            "found": False,
            "existed_last_24h": recent > 0,
            "hint": (
                "Pod not known to kube-state-metrics right now. If it existed within 24h it "
                "was deleted/replaced — check list_pods for its successor (hash suffixes change)."
            ),
        }

    out = {"namespace": namespace, "pod": pod, "found": True}
    out["node"] = info[0]["metric"].get("node") or "(not scheduled to a node)"

    created = _q("kube_pod_created" + sel)
    if created:
        out["age_seconds"] = int(time.time() - _safe_float(created[0]["value"][1]))

    owners = _q("kube_pod_owner" + sel)
    if owners:
        out["owner"] = {
            "kind": owners[0]["metric"].get("owner_kind"),
            "name": owners[0]["metric"].get("owner_name"),
        }

    phase = [r["metric"].get("phase") for r in _q(f"kube_pod_status_phase{sel} == 1")]
    out["phase"] = phase[0] if phase else "unknown"

    unschedulable = _q(
        "kube_pod_status_scheduled" + _label_selector(
            f'namespace="{namespace}"', f'pod="{pod}"', 'condition="false"'
        ) + " == 1"
    )
    out["unschedulable"] = bool(unschedulable)

    waiting = _q(f"kube_pod_container_status_waiting_reason{sel} == 1")
    init_waiting = _q(f"kube_pod_init_container_status_waiting_reason{sel} == 1")
    out["containers_waiting"] = [
        {"container": r["metric"].get("container"), "reason": r["metric"].get("reason")}
        for r in waiting
    ] + [
        {"container": r["metric"].get("container"), "reason": r["metric"].get("reason"), "init_container": True}
        for r in init_waiting
    ]

    restarts = _q(f"sum by (container) (kube_pod_container_status_restarts_total{sel})")
    out["restarts_by_container"] = {
        r["metric"].get("container"): int(_safe_float(r["value"][1])) for r in restarts
    }

    terminated = _q(f"kube_pod_container_status_last_terminated_reason{sel} == 1")
    out["last_termination_reasons"] = [
        {"container": r["metric"].get("container"), "reason": r["metric"].get("reason")}
        for r in terminated
    ]

    exit_codes = _q(f"kube_pod_container_status_last_terminated_exitcode{sel}")
    if exit_codes:
        out["last_exit_codes"] = {
            r["metric"].get("container"): int(_safe_float(r["value"][1])) for r in exit_codes
        }

    status_reason = [r["metric"].get("reason") for r in _q(f"kube_pod_status_reason{sel} == 1")]
    if status_reason:
        out["pod_status_reason"] = status_reason[0]

    # Kubernetes Events carry the exact failure messages metrics don't
    # (e.g. FailedScheduling: "0/11 nodes are available: insufficient memory").
    events, err = _k8s_events(namespace, "Pod", pod)
    if err:
        out["events"] = f"unavailable: {err}"
    else:
        out["events"] = [{k: v for k, v in e.items() if k != "object"} for e in events[:8]]

    requests = _q(f"sum by (resource) (kube_pod_container_resource_requests{sel})")
    out["resource_requests"] = {
        r["metric"].get("resource"): _safe_float(r["value"][1]) for r in requests
    }

    hints = []
    if out["phase"] == "Pending" and out["unschedulable"]:
        hints.append(
            "Pending because the scheduler cannot place it: insufficient CPU/memory on any "
            "node, or unsatisfiable node selectors/taints. Compare resource_requests with "
            "node capacity (query_prometheus) and check recent_changes for competing arrivals."
        )
    for w in out["containers_waiting"]:
        reason = (w.get("reason") or "")
        if reason in ("ImagePullBackOff", "ErrImagePull"):
            hints.append(f"Container {w.get('container')}: image cannot be pulled — wrong image ref or missing pull secret.")
        elif reason == "CreateContainerConfigError":
            hints.append(f"Container {w.get('container')}: a referenced ConfigMap or Secret is missing.")
        elif reason == "CrashLoopBackOff":
            hints.append(f"Container {w.get('container')}: crashing after start — check search_logs for this pod.")
    if out["phase"] == "Pending" and not out["unschedulable"] and not out["containers_waiting"]:
        hints.append(
            "Pending but scheduled with no waiting reason visible in metrics — often a volume "
            "attach/mount issue or an init container still running; check the events list "
            "above for the exact message."
        )
    out["diagnosis_hints"] = hints
    return out


# Per kind: the metric-name label, and the kube-state-metrics series holding the
# desired and ready counts. Desired comes from the controller's spec, so it is
# there even when the workload has no pods.
_WORKLOAD_KINDS = {
    "Deployment": (
        "deployment", "kube_deployment_spec_replicas", "kube_deployment_status_replicas_available",
    ),
    "StatefulSet": (
        "statefulset", "kube_statefulset_replicas", "kube_statefulset_status_replicas_ready",
    ),
    "DaemonSet": (
        "daemonset", "kube_daemonset_status_desired_number_scheduled", "kube_daemonset_status_number_ready",
    ),
}

_IMAGE_REASONS = {"ImagePullBackOff", "ErrImagePull", "InvalidImageName", "ErrImageNeverPull"}
_CONFIG_REASONS = {"CreateContainerConfigError", "CreateContainerError", "RunContainerError"}


def _scalar(query: str):
    """Largest sample of an instant query, or None when it returns no data."""
    result = prom.custom_query(query=query)
    return max((_safe_float(r["value"][1]) for r in result), default=None)


def _try_scalar(query: str):
    """_scalar for supporting detail: a failed query reads as no data."""
    try:
        return _scalar(query)
    except Exception:
        return None


def _try_query(query: str) -> list:
    try:
        return prom.custom_query(query=query)
    except Exception:
        return []


def _diagnose_zero(namespace: str, name: str, kind: str, sel: str) -> dict:
    """Verdict for a Deployment/StatefulSet whose spec asks for 0 replicas."""
    label, desired_metric, _ = _WORKLOAD_KINDS[kind]
    out = {
        "verdict": "SCALED_TO_ZERO",
        "root_cause": (
            f"{kind} {name} has a desired replica count of 0, so Kubernetes is not "
            "supposed to run any pods for it. It is switched off, not failing."
        ),
        "explains_failure": True,
    }

    # The last non-zero count, and when it ended: Events expire after about an
    # hour, but Prometheus keeps the history.
    last_up = _try_scalar(f"max_over_time(timestamp({desired_metric}{sel} > 0)[7d:5m])")
    previous = _try_scalar(f"{desired_metric}{sel} @ {last_up:.0f}") if last_up else None
    if previous:
        ago = duration_seconds(max(0, int(time.time() - last_up)))
        out["scaled_down"] = f"about {ago} ago, from {int(previous)} replica(s)"
    else:
        out["scaled_down"] = "no non-zero count in the last 7 days of metrics"

    # One workload at 0 is a targeted change; most of them at 0 means the whole
    # environment was stopped, which has a different fix.
    in_ns = f'{{namespace="{namespace}"}}'
    total = int(_try_scalar(f"count({desired_metric}{in_ns})") or 0)
    zeros = int(_try_scalar(f"count({desired_metric}{in_ns} == 0)") or 0)
    out["also_at_zero"] = f"{zeros} of {total} {kind}s in {namespace} are at 0, including this one"
    if total >= 5 and zeros / total >= 0.5:
        out["fix"] = (
            "Most of the namespace is scaled to 0, so the environment was probably stopped as a "
            "whole. Start it with the SAS Viya start procedure instead of scaling one workload."
        )
    else:
        count = int(previous) if previous else "<intended-count>"
        out["fix"] = f"kubectl -n {namespace} scale {kind.lower()} {name} --replicas={count}"
    out["not_known"] = (
        "Who or what set it to 0. If a manifest or operator sets it, scaling by hand will be reverted."
    )
    return out


def _diagnose_pods(namespace: str, name: str, kind: str) -> dict:
    """Verdict for a workload that wants more pods than it has ready."""
    # A Deployment owns pods through ReplicaSets named <deployment>-<hash>.
    owner = (
        f'owner_kind="ReplicaSet",owner_name=~"{name}-[a-z0-9]+"'
        if kind == "Deployment"
        else f'owner_kind="{kind}",owner_name="{name}"'
    )
    owned = _try_query(f'kube_pod_owner{{namespace="{namespace}",{owner}}}')
    pods = sorted({r["metric"].get("pod") for r in owned if r["metric"].get("pod")})[:20]

    if not pods:
        # The controller reports why it cannot create pods on itself or its ReplicaSet.
        items, err = _k8s_events(namespace, "ReplicaSet" if kind == "Deployment" else kind)
        failed = [
            e for e in items
            if e["reason"] == "FailedCreate"
            and (e["object"] == name or re.fullmatch(re.escape(name) + r"-[a-z0-9]+", e["object"]))
        ]
        out = {
            "verdict": "PODS_NOT_CREATED",
            "root_cause": (
                f"Kubernetes cannot create the pods: {failed[0]['message']}" if failed
                else "Pods are wanted but none exist, and no event says why."
            ),
            "explains_failure": bool(failed),
        }
        if not failed:
            out["next_check"] = (
                f"Run kubectl -n {namespace} describe {kind.lower()} {name}; usual causes are a "
                "resource quota, an admission webhook or a missing ServiceAccount."
            )
        if err:
            out["events_unavailable"] = err
        return out

    sel = f'{{namespace="{namespace}",pod=~"{"|".join(pods)}"}}'
    waiting = [
        (r["metric"].get("pod"), r["metric"].get("container"), r["metric"].get("reason"))
        for metric in (
            "kube_pod_container_status_waiting_reason",
            "kube_pod_init_container_status_waiting_reason",
        )
        for r in _try_query(f"{metric}{sel} == 1")
    ]
    oom = {
        (r["metric"].get("pod"), r["metric"].get("container"))
        for r in _try_query(f"kube_pod_container_status_last_terminated_reason{sel} == 1")
        if r["metric"].get("reason") == "OOMKilled"
    }
    unscheduled = [
        r["metric"].get("pod")
        for r in _try_query(f'kube_pod_status_scheduled{sel[:-1]},condition="false"}} == 1')
    ]

    def _event_text(pod: str) -> str:
        items, _ = _k8s_events(namespace, "Pod", pod)
        return next((e["message"] for e in items if e["type"] == "Warning"), "")

    def _first(reasons: set):
        return next((w for w in waiting if w[2] in reasons), None)

    hit = _first(_IMAGE_REASONS)
    if hit:
        pod, container, reason = hit
        return {
            "verdict": "IMAGE_PULL_FAILED",
            "root_cause": f"The image for container {container} cannot be pulled ({reason}).",
            "explains_failure": True,
            "pod": pod,
            "event": _event_text(pod),
        }
    hit = _first(_CONFIG_REASONS)
    if hit:
        pod, container, reason = hit
        return {
            "verdict": "CONTAINER_CONFIG_ERROR",
            "root_cause": (
                f"Container {container} cannot be started ({reason}), often because a referenced "
                "ConfigMap or Secret is missing."
            ),
            "explains_failure": True,
            "pod": pod,
            "event": _event_text(pod),
        }
    hit = _first({"CrashLoopBackOff"})
    if hit:
        pod, container, _ = hit
        if (pod, container) in oom:
            return {
                "verdict": "OOM_KILLED",
                "root_cause": f"Container {container} keeps being killed for exceeding its memory limit.",
                "explains_failure": True,
                "pod": pod,
            }
        return {
            "verdict": "CRASH_LOOPING",
            "root_cause": f"Container {container} starts and then exits repeatedly; its log says why.",
            "explains_failure": False,
            "pod": pod,
            "next_check": f"get_pod_logs(pod={pod}, container={container}, previous=true)",
        }
    if unscheduled:
        return {
            "verdict": "UNSCHEDULABLE",
            "root_cause": "The scheduler cannot place the pod on any node.",
            "explains_failure": True,
            "pod": unscheduled[0],
            "event": _event_text(unscheduled[0]),
        }

    ready = {
        r["metric"].get("pod")
        for r in _try_query(f'kube_pod_status_ready{sel[:-1]},condition="true"}} == 1')
    }
    pod = next((p for p in pods if p not in ready), pods[0])
    return {
        "verdict": "NOT_READY",
        "root_cause": "Pods exist but are not ready: still starting, or failing their readiness probe.",
        "explains_failure": False,
        "pod": pod,
        "event": _event_text(pod),
        "next_check": f"get_pod_logs(pod={pod})",
    }


@mcp.tool()
def describe_workload(namespace: str, name: str) -> dict:
    """Why isn't workload X running? CALL FIRST when the user names a Deployment,
    StatefulSet or DaemonSet ("why is sas-launcher not working"). Returns a
    computed verdict and root cause from desired vs ready replicas, including
    scaled to 0, which list_pods and describe_pod cannot show (no pods exist).

    When explains_failure is true the root cause is established: report it and
    stop. When false, run next_check.

    Args:
        namespace: The workload's namespace.
        name: The workload name, e.g. 'sas-launcher' (not a pod name).
    """
    # The client truncates results, so the verdict must stay first in the output.
    if not _NAMESPACE_RE.fullmatch(namespace):
        return {"error": f"'{namespace}' is not a valid namespace name."}
    name = re.sub(r"[\s_]+", "-", name.strip().lower().rsplit("/", 1)[-1])
    if not _POD_NAME_RE.fullmatch(name):
        return {"error": f"'{name}' is not a valid workload name."}

    try:
        for kind, (label, desired_metric, ready_metric) in _WORKLOAD_KINDS.items():
            sel = f'{{namespace="{namespace}",{label}="{name}"}}'
            desired = _scalar(desired_metric + sel)
            if desired is not None:
                break
        else:
            return _workload_not_found(namespace, name)
        ready = _scalar(ready_metric + sel)
    except Exception as exc:
        return {"error": f"Query failed: {exc}"}

    desired = int(desired)
    updated = paused = None
    if kind == "Deployment":
        updated = _try_scalar("kube_deployment_status_replicas_updated" + sel)
        paused = bool(_try_scalar("kube_deployment_spec_paused" + sel))

    if desired == 0 and kind == "DaemonSet":
        verdict = {
            "verdict": "NO_MATCHING_NODES",
            "root_cause": f"No node matches DaemonSet {name}'s node selector and tolerations, so it runs nowhere.",
            "explains_failure": True,
        }
    elif desired == 0:
        verdict = _diagnose_zero(namespace, name, kind, sel)
    elif ready is None:
        verdict = {
            "verdict": "UNKNOWN",
            "root_cause": "The ready count is missing from the metrics, so the state cannot be judged.",
            "explains_failure": False,
            "next_check": "list_failing_targets (is kube-state-metrics being scraped?)",
        }
    elif ready < desired:
        verdict = _diagnose_pods(namespace, name, kind)
    elif updated is not None and updated < desired:
        verdict = {
            "verdict": "ROLLOUT_PAUSED" if paused else "ROLLOUT_INCOMPLETE",
            "root_cause": (
                f"Only {int(updated)} of {desired} replicas run the latest version"
                + (" because the Deployment is paused." if paused else "; the rollout has not finished.")
            ),
            "explains_failure": bool(paused),
        }
        if not paused:
            verdict["next_check"] = f"recent_changes(namespace={namespace})"
    else:
        verdict = {
            "verdict": "ALL_READY",
            "root_cause": "None at this level: every desired pod is ready, so any fault is inside the application.",
            "explains_failure": False,
            "next_check": f"search_logs for {name} errors",
        }

    out = {**verdict, "namespace": namespace, "workload": f"{kind}/{name}", "desired": desired}
    if ready is not None:
        out["ready"] = int(ready)
    if paused:
        out["paused"] = True

    hpa_target = f'{{namespace="{namespace}",scaletargetref_kind="{kind}",scaletargetref_name="{name}"}}'
    hpa = _try_query("kube_horizontalpodautoscaler_info" + hpa_target)
    if hpa:
        hpa_name = hpa[0]["metric"].get("horizontalpodautoscaler")
        hpa_sel = f'{{namespace="{namespace}",horizontalpodautoscaler="{hpa_name}"}}'
        low = _try_scalar("kube_horizontalpodautoscaler_spec_min_replicas" + hpa_sel)
        high = _try_scalar("kube_horizontalpodautoscaler_spec_max_replicas" + hpa_sel)
        if low is not None and high is not None:
            out["autoscaler"] = f"{hpa_name}: min {int(low)}, max {int(high)}"
            if desired == 0:
                out["autoscaler"] += " (does nothing while desired is 0)"

    events, err = _k8s_events(namespace, kind, name)
    if err:
        out["events"] = f"unavailable: {err}"
    elif events:
        out["events"] = [f"{e['reason']}: {e['message']}" for e in events[:3]]
    return {k: v for k, v in out.items() if v != ""}


def _workload_not_found(namespace: str, name: str) -> dict:
    """Separate a wrong name from a namespace that has no workload metrics at all."""
    known, similar = 0, []
    term = name.removeprefix("sas-")
    for kind, (label, desired_metric, _) in _WORKLOAD_KINDS.items():
        for r in prom.custom_query(query=f'{desired_metric}{{namespace="{namespace}"}}'):
            known += 1
            other = r["metric"].get(label) or ""
            if term in other:
                similar.append(f"{kind}/{other} (desired {int(_safe_float(r['value'][1]))})")
    if not known:
        return {
            "verdict": "UNKNOWN",
            "root_cause": (
                f"No workload metrics exist for namespace {namespace}: the namespace is wrong, or "
                "kube-state-metrics is not being scraped."
            ),
            "explains_failure": False,
            "next_check": "list_viya_namespaces, then list_failing_targets",
        }
    return {
        "verdict": "NOT_FOUND",
        "root_cause": f"No Deployment, StatefulSet or DaemonSet named {name} exists in {namespace}.",
        "explains_failure": not similar,
        "similar_workloads": sorted(similar)[:10],
        **({"next_check": "describe_workload with the matching name"} if similar else {}),
    }


# Tool 3: search_docs (RAG as a tool)
 
@mcp.tool()
def search_docs(query: str, top_k: int = 5) -> str:
    """Search the SAS Viya Monitoring documentation for relevant passages.
 
    Call this for conceptual or how-to questions the Prometheus tools can't
    answer from live metrics: what a component does, how to configure or deploy
    it, what an alert means, or troubleshooting steps. Returns ranked passages,
    each with its source file/heading and a relevance score.
 
    Args:
        query: A natural-language question or keywords to look up in the docs.
        top_k: How many passages to return (default 5; keep it <= ~10).
    """
    try:
        return _docs().search(query, top_k)
    except Exception as exc:
        # Degrade gracefully: a docs/embeddings issue must never surface as a
        # server error to the operational tools.
        return f"Documentation search is currently unavailable: {exc}"
 
 
@mcp.tool()
def docs_index_stats() -> str:
    """Report how many documentation chunks are indexed, and from which sources."""
    try:
        idx = _docs()
    except Exception as exc:
        return f"Documentation index is not available: {exc}"
    sources = sorted({c.source for c in idx.chunks})
    return f"{len(idx.chunks)} chunks indexed from {len(sources)} source(s):\n" + "\n".join(sources)
 
 
if __name__ == "__main__":
    if os.getenv("WARM_INDEX", "").lower() in ("1", "true", "yes"):
        try:
            _docs()
            print(f"[v4m-mcp] docs index ready: {len(_docs_index.chunks)} chunks")
        except Exception as exc:
            print(f"[v4m-mcp] docs index warm-up skipped: {exc}")
 
    # The Grafana chatbot plugin calls this server directly from the browser
    # (no backend proxy), so it needs CORS. ALLOWED_ORIGIN is comma-separated;
    # defaults to "*" to match the already-accepted no-auth posture of this
    # endpoint — tighten to the real Grafana origin(s) when auth is added.
    allowed_origins = [
        o.strip() for o in os.getenv("ALLOWED_ORIGIN", "*").split(",") if o.strip()
    ]

    mcp.run(
        transport="http",
        host="0.0.0.0",
        port=int(os.getenv("PORT", "8000")),
        middleware=[
            Middleware(
                CORSMiddleware,
                allow_origins=allowed_origins,
                allow_methods=["GET", "POST", "OPTIONS", "DELETE"],
                allow_headers=["*"],
                # Browsers hide cross-origin response headers from JS fetch()
                # unless explicitly exposed — the MCP streamable-http client
                # reads mcp-session-id from the initialize response to tag
                # every subsequent request. Without this, the session ID is
                # silently dropped and every request after initialize fails.
                expose_headers=["mcp-session-id"],
            ),
        ],
    )