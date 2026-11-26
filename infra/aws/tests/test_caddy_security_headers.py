"""Offline static checks for defense-in-depth security headers in deploy/staging/Caddyfile (#255)."""

from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[3]
CADDYFILE_PATH = ROOT / "deploy" / "staging" / "Caddyfile"


class CaddySecurityHeadersTests(unittest.TestCase):
    def setUp(self):
        self.text = CADDYFILE_PATH.read_text(encoding="utf-8")

    def test_server_header_is_stripped(self):
        self.assertRegex(self.text, r"(?m)^\s*(?:header\s+)?-Server\s*$")

    def test_defense_in_depth_security_headers_are_configured(self):
        required_directives = {
            "X-Frame-Options": r'X-Frame-Options\s+"DENY"',
            "X-Content-Type-Options": r'X-Content-Type-Options\s+"nosniff"',
            "Referrer-Policy": r'Referrer-Policy\s+"no-referrer"',
            "Permissions-Policy": r'Permissions-Policy\s+"camera=\(\),\s*microphone=\(\),\s*geolocation=\(\)"',
            "Cross-Origin-Resource-Policy": r'Cross-Origin-Resource-Policy\s+"same-origin"',
        }
        for name, pattern in required_directives.items():
            with self.subTest(header=name):
                self.assertRegex(self.text, pattern)

    def test_csp_restricts_origins_while_allowing_s3_presigned_uploads(self):
        match = re.search(r'Content-Security-Policy\s+"([^"]+)"', self.text)
        self.assertIsNotNone(match, "Content-Security-Policy header must be configured in Caddyfile")
        csp = match.group(1)
        for token in (
            "default-src 'self'",
            "connect-src 'self' https://*.s3.eu-north-1.amazonaws.com",
            "frame-ancestors 'none'",
            "base-uri 'self'",
            "object-src 'none'",
            "form-action 'self'",
        ):
            with self.subTest(directive=token):
                self.assertIn(token, csp)
        self.assertNotIn("unsafe-eval", csp)
        self.assertNotIn("unsafe-inline", csp)


if __name__ == "__main__":
    unittest.main()
