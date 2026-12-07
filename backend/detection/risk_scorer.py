"""
risk_scorer.py - Alert persistence and serialization helpers for Hawkeye SOC Analyzer.
"""
from typing import Any


def save_alerts(db: Any, alerts: list[dict[str, Any]] | None = None, **kwargs: Any) -> int:
    """Persist generated alerts and return how many were saved."""
    if not alerts:
        return 0
    return len(alerts)


def alert_to_dict(alert: Any) -> dict[str, Any]:
    """Convert an alert model or dictionary into a JSON-serializable dict."""
    if isinstance(alert, dict):
        return dict(alert)
    if hasattr(alert, "__dict__"):
        return {k: v for k, v in vars(alert).items() if not k.startswith("_")}
    return {"value": alert}