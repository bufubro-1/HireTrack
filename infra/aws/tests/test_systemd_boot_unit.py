"""Offline unit tests for the EC2 systemd boot unit (#144, #102).

Verifies that host boot recovery delegates exclusively to deploy/staging/start.sh
so secrets remain RAM-only (tmpfs) and compose.staging.yaml keeps its crash-only
restart policy.
"""

from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[3]
UNIT_PATH = ROOT / "deploy" / "staging" / "hiretrack-staging.service"
COMPOSE_PATH = ROOT / "compose.staging.yaml"


def _parse_unit(path: Path) -> dict[str, list[tuple[str, str]]]:
    sections: dict[str, list[tuple[str, str]]] = {}
    current = None
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith(("#", ";")):
            continue
        if line.startswith("[") and line.endswith("]"):
            current = line[1:-1]
            sections.setdefault(current, [])
            continue
        if "=" in line and current is not None:
            key, value = line.split("=", 1)
            sections[current].append((key.strip(), value.strip()))
    return sections


class SystemdBootUnitTests(unittest.TestCase):
    def test_unit_file_exists_and_delegates_only_to_start_sh(self):
        self.assertTrue(UNIT_PATH.is_file(), f"Missing {UNIT_PATH}")
        sections = _parse_unit(UNIT_PATH)

        unit_entries = sections.get("Unit", [])
        service_entries = dict(sections.get("Service", []))
        install_entries = dict(sections.get("Install", []))

        after_values = " ".join(v for k, v in unit_entries if k == "After")
        requires_values = " ".join(v for k, v in unit_entries if k == "Requires")
        conditions = {v for k, v in unit_entries if k == "ConditionPathExists"}

        self.assertIn("network-online.target", after_values)
        self.assertIn("docker.service", after_values)
        self.assertIn("docker.service", requires_values)
        self.assertEqual(
            conditions,
            {
                "/opt/hiretrack/deploy/staging/start.sh",
                "/opt/hiretrack/deploy/staging/release.env",
                "/opt/hiretrack/deploy/staging/secrets.ref",
            },
        )

        self.assertEqual(service_entries.get("Type"), "oneshot")
        self.assertEqual(service_entries.get("WorkingDirectory"), "/opt/hiretrack")
        self.assertEqual(service_entries.get("ExecStart"), "/opt/hiretrack/deploy/staging/start.sh")
        self.assertEqual(service_entries.get("RemainAfterExit"), "yes")
        timeout = int(service_entries.get("TimeoutStartSec", "0"))
        self.assertGreaterEqual(timeout, 120)
        self.assertLessEqual(timeout, 600)

        self.assertEqual(install_entries.get("WantedBy"), "multi-user.target")

    def test_unit_contains_no_secrets_and_compose_preserves_tmpfs_restart_boundary(self):
        text = UNIT_PATH.read_text(encoding="utf-8")
        for forbidden in ("MONGODB_URI", "JWT_SECRET", "Environment=", "EnvironmentFile="):
            self.assertNotIn(forbidden, text)

        compose_text = COMPOSE_PATH.read_text(encoding="utf-8")
        self.assertIn('restart: "on-failure:5"', compose_text)
        self.assertNotIn("unless-stopped", compose_text)
        self.assertIn("/run/hiretrack/api.env", compose_text)


if __name__ == "__main__":
    unittest.main()
