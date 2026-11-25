"""Offline repository secret-hygiene regression tests (#213, NFR-04/NFR-05).

Ensures that no non-example environment files, private keys, or live credential
patterns are tracked in the Git working tree, and verifies that the pattern
detectors catch synthetic credential strings in memory.
"""

from pathlib import Path
import re
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[2]

ALLOWED_ENV_EXAMPLES = {
    "backend/.env.example",
    "frontend/.env.example",
    "deploy/staging/release.env.example",
    "deploy/staging/secrets.ref.example",
}

FORBIDDEN_PATH_PATTERNS = (
    re.compile(r"(^|/)\.env(\..+)?$"),
    re.compile(r"\.(pem|key|p12|pfx)$", re.IGNORECASE),
    re.compile(r"^deploy/staging/(release\.env|secrets\.ref|worker-secrets\.ref)$"),
)

CREDENTIAL_PATTERNS = {
    "aws_access_key_id": re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    "google_api_key": re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"),
    "github_token": re.compile(
        r"\b(?:gh[pousr]_[A-Za-z0-9_]{36,}|github_pat_[A-Za-z0-9_]{22,})\b"
    ),
    "private_key_block": re.compile(
        r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"
    ),
}

# Matches MongoDB SRV URIs containing credentials (user:pass@host) so we can
# reject any URI that does not use an explicit synthetic/example host or placeholder.
MONGODB_SRV_CREDENTIAL_RE = re.compile(
    r"mongodb\+srv://([^/\s\"'`]+@[^/\s\"'`?]+)", re.IGNORECASE
)

SAFE_MONGODB_SRV_MARKERS = (
    "<url_encoded_password>",
    "<cluster_host>",
    ".example.test",
    "localhost",
    "127.0.0.1",
)


def find_forbidden_tracked_paths(paths: list[str]) -> list[str]:
    violations: list[str] = []
    for rel_path in paths:
        if rel_path in ALLOWED_ENV_EXAMPLES:
            continue
        if any(pattern.search(rel_path) for pattern in FORBIDDEN_PATH_PATTERNS):
            violations.append(rel_path)
    return violations


def scan_text_for_credentials(content: str) -> list[str]:
    findings: list[str] = []
    for label, pattern in CREDENTIAL_PATTERNS.items():
        if pattern.search(content):
            findings.append(label)
    for match in MONGODB_SRV_CREDENTIAL_RE.finditer(content):
        authority = match.group(1).lower()
        if not any(marker in authority for marker in SAFE_MONGODB_SRV_MARKERS):
            findings.append("mongodb_srv_credentials")
    return findings


def _git_tracked_files() -> list[str]:
    out = subprocess.check_output(
        ["git", "ls-files", "-z"], cwd=ROOT
    ).decode("utf-8")
    return [entry for entry in out.split("\0") if entry]


class SecretHygieneTest(unittest.TestCase):
    def test_no_forbidden_secret_or_env_files_are_tracked(self) -> None:
        tracked = _git_tracked_files()
        self.assertTrue(tracked, "git ls-files returned an empty file list")
        violations = find_forbidden_tracked_paths(tracked)
        self.assertEqual(
            violations,
            [],
            f"Forbidden environment or key files tracked in Git: {violations}",
        )

    def test_no_tracked_files_contain_live_credential_patterns(self) -> None:
        failures: dict[str, list[str]] = {}
        for rel_path in _git_tracked_files():
            file_path = ROOT / rel_path
            if not file_path.is_file():
                continue
            try:
                content = file_path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            findings = scan_text_for_credentials(content)
            if findings:
                failures[rel_path] = findings
        self.assertEqual(
            failures,
            {},
            f"Tracked files matched credential patterns: {failures}",
        )

    def test_detector_rejects_synthetic_forbidden_paths_and_credentials(self) -> None:
        sample_paths = [
            ".env",
            "backend/.env",
            "frontend/.env.local",
            "certs/server.pem",
            "certs/private.key",
            "deploy/staging/release.env",
            "deploy/staging/secrets.ref",
            "backend/.env.example",
            "frontend/.env.example",
        ]
        self.assertEqual(
            find_forbidden_tracked_paths(sample_paths),
            [
                ".env",
                "backend/.env",
                "frontend/.env.local",
                "certs/server.pem",
                "certs/private.key",
                "deploy/staging/release.env",
                "deploy/staging/secrets.ref",
            ],
        )

        aws_sample = "AKIA" + "1234567890ABCDEF"
        google_sample = "AIza" + "S" * 35
        gh_sample = "ghp_" + "a" * 36
        pem_sample = "-----BEGIN " + "RSA PRIVATE KEY-----"
        mongo_bad = (
            "mongodb+srv://"
            + "admin:secretPass123@"
            + "cluster0.abcd.mongodb.net/hiretrack"
        )
        mongo_good = (
            "mongodb+srv://hiretrack_app:<URL_ENCODED_PASSWORD>@<CLUSTER_HOST>/hiretrack"
        )

        self.assertIn("aws_access_key_id", scan_text_for_credentials(aws_sample))
        self.assertIn("google_api_key", scan_text_for_credentials(google_sample))
        self.assertIn("github_token", scan_text_for_credentials(gh_sample))
        self.assertIn("private_key_block", scan_text_for_credentials(pem_sample))
        self.assertIn("mongodb_srv_credentials", scan_text_for_credentials(mongo_bad))
        self.assertEqual(scan_text_for_credentials(mongo_good), [])

    def test_this_test_file_itself_passes_credential_scan(self) -> None:
        self_content = Path(__file__).read_text(encoding="utf-8")
        self.assertEqual(scan_text_for_credentials(self_content), [])


if __name__ == "__main__":
    unittest.main()
