"""
backend/utils/threat_intel.py - IP reputation & threat intelligence helper.
"""
from __future__ import annotations

import ipaddress
import os
from functools import lru_cache
from typing import Any

import requests

# Example known malicious / scanner ranges for local testing (customize as needed)
KNOWN_MALICIOUS_CIDRS = {
    "198.51.100.0/24": ("Simulated Scanner / C2 Range", 25.0),
    "203.0.113.0/24": ("Known Brute-Force Source Block", 20.0),
}

KNOWN_MALICIOUS_IPS = {
    # "45.33.32.156": ("Nmap Scanme / Lab Indicator", 15.0),
}


def _load_env_blocklist() -> set[str]:
    """Optional comma-separated IPs/CIDRs via THREAT_INTEL_BLOCKLIST."""
    raw = os.getenv("THREAT_INTEL_BLOCKLIST", "")
    return {item.strip() for item in raw.split(",") if item.strip()}


@lru_cache(maxsize=2048)
def _query_external_feed(ip_str: str) -> dict[str, Any] | None:
    """
    Optional external lookup (e.g. AbuseIPDB) when ABUSEIPDB_API_KEY is set.
    Fails safely if offline or rate-limited.
    """
    api_key = os.getenv("ABUSEIPDB_API_KEY", "").strip()
    if not api_key:
        return None

    try:
        resp = requests.get(
            "https://api.abuseipdb.com/api/v2/check",
            headers={"Key": api_key, "Accept": "application/json"},
            params={"ipAddress": ip_str, "maxAgeInDays": 30},
            timeout=3,
        )
        if resp.status_code != 200:
            return None
        data = resp.json().get("data", {})
        score = int(data.get("abuseConfidenceScore", 0))
        if score >= 50:
            return {
                "reputation": "malicious",
                "risk_boost": min(30.0, score * 0.3),
                "tags": ["external-feed", "high-abuse-confidence"],
                "reason": f"AbuseIPDB confidence score {score}%",
                "source": "abuseipdb",
            }
        if score >= 15:
            return {
                "reputation": "suspicious",
                "risk_boost": 10.0,
                "tags": ["external-feed", "moderate-abuse-confidence"],
                "reason": f"AbuseIPDB confidence score {score}%",
                "source": "abuseipdb",
            }
    except Exception:
        return None

    return None


def lookup_ip_reputation(ip_str: str | None) -> dict[str, Any]:
    """
    Evaluate a source IP against local/env indicators, bogon/private ranges,
    and optional external threat intelligence.
    """
    if not ip_str:
        return {
            "ip": "",
            "reputation": "unknown",
            "risk_boost": 0.0,
            "tags": ["missing-ip"],
            "reason": "No source IP provided",
            "source": "local",
        }

    try:
        ip_obj = ipaddress.ip_address(ip_str.strip())
    except ValueError:
        return {
            "ip": ip_str,
            "reputation": "invalid",
            "risk_boost": 0.0,
            "tags": ["malformed-ip"],
            "reason": "Invalid IP address format",
            "source": "local",
        }

    ip_clean = str(ip_obj)

    # 1. Exact IP blocklist match
    if ip_clean in KNOWN_MALICIOUS_IPS:
        label, boost = KNOWN_MALICIOUS_IPS[ip_clean]
        return {
            "ip": ip_clean,
            "reputation": "malicious",
            "risk_boost": boost,
            "tags": ["blocklist-ip", "known-threat"],
            "reason": label,
            "source": "local-blocklist",
        }

    # 2. CIDR blocklist match (runs before bogon check so test/C2 CIDRs match)
    for cidr, (label, boost) in KNOWN_MALICIOUS_CIDRS.items():
        if ip_obj in ipaddress.ip_network(cidr, strict=False):
            return {
                "ip": ip_clean,
                "reputation": "malicious",
                "risk_boost": boost,
                "tags": ["blocklist-cidr", cidr],
                "reason": f"{label} ({cidr})",
                "source": "local-cidr",
            }

    # 3. Environment-supplied indicators (IP or CIDR)
    for entry in _load_env_blocklist():
        try:
            if "/" in entry and ip_obj in ipaddress.ip_network(entry, strict=False):
                return {
                    "ip": ip_clean,
                    "reputation": "malicious",
                    "risk_boost": 20.0,
                    "tags": ["env-blocklist", entry],
                    "reason": f"Matched custom CIDR {entry}",
                    "source": "env",
                }
            if ip_clean == entry:
                return {
                    "ip": ip_clean,
                    "reputation": "malicious",
                    "risk_boost": 20.0,
                    "tags": ["env-blocklist"],
                    "reason": "Matched custom IP blocklist",
                    "source": "env",
                }
        except ValueError:
            continue

    # 4. Non-routable / bogon / internal ranges
    tags: list[str] = []
    if ip_obj.is_private:
        tags.append("rfc1918-private")
    if ip_obj.is_loopback:
        tags.append("loopback")
    if ip_obj.is_link_local:
        tags.append("link-local")
    if ip_obj.is_multicast:
        tags.append("multicast")
    if ip_obj.is_reserved:
        tags.append("reserved-bogon")
    if ip_obj.is_unspecified:
        tags.append("unspecified-bogon")

    if tags:
        primary_tag = tags[0]
        return {
            "ip": ip_clean,
            "reputation": "internal_or_bogon",
            "risk_boost": 0.0,
            "tags": tags,
            "reason": f"Non-public address ({primary_tag})",
            "source": "ipaddress",
        }

    # 5. Optional external feed lookup
    ext = _query_external_feed(ip_clean)
    if ext:
        return {"ip": ip_clean, **ext}

    return {
        "ip": ip_clean,
        "reputation": "public_unlisted",
        "risk_boost": 0.0,
        "tags": ["public-ip"],
        "reason": "Public IP not found in local or external threat lists",
        "source": "local",
    }