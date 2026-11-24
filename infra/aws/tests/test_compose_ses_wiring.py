"""Offline static checks for compose.staging.yaml SES & candidate-access passthrough (#127, #90)."""

from pathlib import Path
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[3]
COMPOSE_PATH = ROOT / "compose.staging.yaml"
RELEASE_ENV_EXAMPLE = ROOT / "deploy" / "staging" / "release.env.example"
SECRETS_REF_EXAMPLE = ROOT / "deploy" / "staging" / "secrets.ref.example"


class ComposeSesWiringTests(unittest.TestCase):
    def test_api_environment_keeps_candidate_access_off_by_default_and_passes_optional_ses_vars(self):
        compose = yaml.safe_load(COMPOSE_PATH.read_text(encoding="utf-8"))
        api_env = compose["services"]["api"]["environment"]

        self.assertEqual(api_env.get("CANDIDATE_ACCESS_ENABLED"), "${CANDIDATE_ACCESS_ENABLED:-false}")
        self.assertEqual(api_env.get("SES_REGION"), "${SES_REGION:-}")
        self.assertEqual(api_env.get("SES_SENDER_EMAIL"), "${SES_SENDER_EMAIL:-}")
        self.assertEqual(api_env.get("NOTIFICATION_DISPATCH_ENABLED"), "${NOTIFICATION_DISPATCH_ENABLED:-false}")
        self.assertEqual(api_env.get("NOTIFICATION_SYNTHETIC_RECIPIENTS"), "${NOTIFICATION_SYNTHETIC_RECIPIENTS:-}")

        for var in (
            "CANDIDATE_ACCESS_CODE_TTL_SECONDS",
            "CANDIDATE_ACCESS_MAX_ATTEMPTS",
            "CANDIDATE_ACCESS_SESSION_TTL_SECONDS",
            "CANDIDATE_ACCESS_REQUEST_WINDOW_SECONDS",
            "CANDIDATE_ACCESS_REQUEST_LIMIT",
            "CANDIDATE_ACCESS_REQUEST_COOLDOWN_SECONDS",
            "CANDIDATE_ACCESS_IP_REQUEST_LIMIT",
        ):
            self.assertEqual(api_env.get(var), f"${{{var}:-}}")

        # Secrets must NEVER be passed through compose environment metadata
        self.assertNotIn("CANDIDATE_ACCESS_HMAC_SECRET", api_env)
        self.assertNotIn("MONGODB_URI", api_env)
        self.assertNotIn("JWT_SECRET", api_env)

    def test_release_and_secrets_examples_document_optional_ses_configuration(self):
        release_text = RELEASE_ENV_EXAMPLE.read_text(encoding="utf-8")
        for key in ("CANDIDATE_ACCESS_ENABLED", "SES_REGION", "SES_SENDER_EMAIL"):
            self.assertIn(key, release_text)
        self.assertNotIn("CANDIDATE_ACCESS_HMAC_SECRET=", release_text)

        secrets_text = SECRETS_REF_EXAMPLE.read_text(encoding="utf-8")
        self.assertIn("CANDIDATE_ACCESS_HMAC_SECRET", secrets_text)


if __name__ == "__main__":
    unittest.main()
