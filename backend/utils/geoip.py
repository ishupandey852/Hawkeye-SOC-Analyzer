"""
geoip.py - GeoIP lookup helper for Hawkeye SOC Analyzer.
"""
import ipaddress


def lookup_ip(ip: str) -> dict[str, str | None]:
    """Return country and city metadata for a given IP address."""
    try:
        addr = ipaddress.ip_address(ip.strip())
        if addr.is_private or addr.is_loopback or addr.is_reserved or addr.is_multicast:
            return {"country": "Private/Local", "city": None}
    except ValueError:
        return {"country": None, "city": None}

    # Safe default when no external GeoIP database/API is configured
    return {"country": None, "city": None}