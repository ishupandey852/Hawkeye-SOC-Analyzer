import unittest
from backend.utils.threat_intel import lookup_ip_reputation


class TestThreatIntel(unittest.TestCase):
    def test_malicious_cidr_boost(self):
        res = lookup_ip_reputation("198.51.100.23")
        self.assertEqual(res["reputation"], "malicious")
        self.assertGreater(res["risk_boost"], 0)

    def test_internal_and_bogon_ips(self):
        for ip in ["10.0.0.45", "192.168.1.10", "127.0.0.1"]:
            res = lookup_ip_reputation(ip)
            self.assertEqual(res["reputation"], "internal_or_bogon")
            self.assertEqual(res["risk_boost"], 0.0)

    def test_public_unlisted_ip(self):
        res = lookup_ip_reputation("8.8.8.8")
        self.assertEqual(res["reputation"], "public_unlisted")
        self.assertEqual(res["risk_boost"], 0.0)


if __name__ == "__main__":
    unittest.main()