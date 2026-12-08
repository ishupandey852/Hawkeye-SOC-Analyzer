"""
detection/risk_scorer.py - Persist alert dicts to the database,
                           deduplicate, and return Alert ORM objects.
"""
from datetime import datetime
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from backend.database import Alert
from backend.utils.geoip import lookup_ip
from backend.utils.logger import get_logger
from backend.utils.threat_intel import lookup_ip_reputation

logger = get_logger(__name__)

AlertDict = Dict[str, Any]


def _format_intel_note(intel: Dict[str, Any]) -> str:
    rep = intel.get("reputation", "unknown")
    if rep in {"internal_or_bogon", "public_unlisted", "unknown", "invalid"}:
        return ""
    tags = ", ".join(intel.get("tags") or [])
    reason = intel.get("reason") or rep
    boost = float(intel.get("risk_boost") or 0.0)
    tag_part = f" [{tags}]" if tags else ""
    boost_part = f" (+{boost:.1f} risk)" if boost > 0 else ""
    return f" | Threat Intel: {rep.upper()} — {reason}{tag_part}{boost_part}"


def save_alerts(alert_dicts: List[AlertDict], db: Session) -> List[Alert]:
    """
    Persist a list of raw alert dicts to the database, skipping duplicates.

    Deduplication key: (source_ip, alert_type) on existing records.
    """
    if not alert_dicts:
        return []

    saved: List[Alert] = []

    for a in alert_dicts:
        source_ip = a.get("source_ip", "0.0.0.0")
        alert_type = a.get("alert_type", "UNKNOWN")

        existing = (
            db.query(Alert)
            .filter(
                Alert.source_ip == source_ip,
                Alert.alert_type == alert_type,
            )
            .first()
        )
        if existing:
            continue  # skip duplicate

        geo = lookup_ip(source_ip)
        intel = lookup_ip_reputation(source_ip)

        base_score = float(a.get("risk_score", 0.0) or 0.0)
        intel_boost = float(intel.get("risk_boost", 0.0) or 0.0)
        final_score = round(min(100.0, base_score + intel_boost), 2)

        description = a.get("description", "")
        intel_note = _format_intel_note(intel)
        if intel_note and intel_note not in description:
            description = f"{description}{intel_note}"

        orm = Alert(
            source_ip=source_ip,
            alert_type=alert_type,
            description=description,
            severity=a.get("severity", "LOW"),
            risk_score=final_score,
            engine=a.get("engine", "RULE"),
            timestamp=a.get("timestamp") or datetime.utcnow(),
            country=geo.get("country"),
        )
        db.add(orm)
        saved.append(orm)

    if saved:
        db.commit()
        logger.info("Saved %d new alerts to DB", len(saved))

    return saved


def alert_to_dict(alert: Alert) -> dict:
    """Serialize an Alert ORM object to a plain dict with live IP reputation."""
    intel = lookup_ip_reputation(alert.source_ip)
    return {
        "id": alert.id,
        "timestamp": alert.timestamp.isoformat() if alert.timestamp else None,
        "source_ip": alert.source_ip,
        "alert_type": alert.alert_type,
        "description": alert.description,
        "severity": alert.severity,
        "risk_score": alert.risk_score,
        "engine": alert.engine,
        "resolved": alert.resolved,
        "country": alert.country,
        "intel": {
            "reputation": intel.get("reputation"),
            "tags": intel.get("tags", []),
            "reason": intel.get("reason"),
            "source": intel.get("source"),
        },
    }