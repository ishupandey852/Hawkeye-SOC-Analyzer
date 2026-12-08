"""
routes_alerts.py - Alert listing, summary, and resolution endpoints.
"""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.database import Alert, get_db
from backend.detection.risk_scorer import alert_to_dict

router = APIRouter(prefix="/alerts", tags=["Alerts"])


@router.get("/summary")
def alerts_summary(db: Session = Depends(get_db)):
    alerts = db.query(Alert).order_by(Alert.timestamp.desc(), Alert.id.desc()).all()

    by_severity = {"HIGH": 0, "MEDIUM": 0, "LOW": 0}
    by_engine: dict[str, int] = {}
    type_counts: dict[str, int] = {}
    unresolved = 0

    for a in alerts:
        sev = (a.severity or "LOW").upper()
        by_severity[sev] = by_severity.get(sev, 0) + 1

        if not a.resolved:
            unresolved += 1

        eng = a.engine or "RULE"
        by_engine[eng] = by_engine.get(eng, 0) + 1

        atype = a.alert_type or "UNKNOWN"
        type_counts[atype] = type_counts.get(atype, 0) + 1

    by_type = [
        {"type": k, "count": v}
        for k, v in sorted(type_counts.items(), key=lambda x: x[1], reverse=True)
    ]

    recent_alerts = [alert_to_dict(a) for a in alerts[:5]]

    return {
        "total": len(alerts),
        "unresolved": unresolved,
        "by_severity": by_severity,
        "by_type": by_type,
        "by_engine": by_engine,
        "recent_alerts": recent_alerts,
    }


@router.get("/")
def list_alerts(
    severity: Optional[str] = Query(default=None),
    resolved: Optional[bool] = Query(default=None),
    source_ip: Optional[str] = Query(default=None),
    reputation: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    query = db.query(Alert)

    if severity and severity.upper() != "ALL":
        query = query.filter(Alert.severity == severity.upper())

    if resolved is not None:
        query = query.filter(Alert.resolved == resolved)

    if source_ip:
        query = query.filter(Alert.source_ip.contains(source_ip.strip()))

    rows = query.order_by(Alert.timestamp.desc(), Alert.id.desc()).all()
    serialized = [alert_to_dict(a) for a in rows]

    if reputation and reputation.lower() != "all":
        rep_target = reputation.strip().lower()
        serialized = [
            item
            for item in serialized
            if (item.get("intel") or {}).get("reputation", "").lower() == rep_target
        ]

    total = len(serialized)
    paginated = serialized[offset : offset + limit]

    return {
        "total": total,
        "alerts": paginated,
    }


@router.patch("/{alert_id}/resolve")
def resolve_alert(alert_id: int, db: Session = Depends(get_db)):
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    alert.resolved = True
    db.commit()
    db.refresh(alert)

    return {
        "status": "resolved",
        "alert": alert_to_dict(alert),
    }