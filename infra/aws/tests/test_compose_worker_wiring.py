"""Offline static checks for the staging Compose worker service (#142).

The worker gets its own secret file so that GEMINI_API_KEY reaches only the worker (#99 decision)
and JWT_SECRET never reaches the worker. The service is behind the ``worker`` profile, so a release
without WORKER_ENABLED=true creates no worker container at all.
"""

from pathlib import Path
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[3]
COMPOSE_PATH = ROOT / "compose.staging.yaml"
STAGING = ROOT / "deploy" / "staging"
WORKER_ENV = "${HIRETRACK_WORKER_ENV_FILE:-/run/hiretrack/worker.env}"
API_ENV = "${HIRETRACK_RUNTIME_ENV_FILE:-/run/hiretrack/api.env}"


def services():
    return yaml.safe_load(COMPOSE_PATH.read_text(encoding="utf-8"))["services"]


def bind_sources(service):
    return [volume["source"] for volume in service.get("volumes", []) if isinstance(volume, dict)]


class ComposeWorkerWiringTests(unittest.TestCase):
    def test_worker_exists_only_under_its_profile(self):
        all_services = services()
        self.assertEqual(all_services["worker"].get("profiles"), ["worker"])
        for name, service in all_services.items():
            if name != "worker":
                self.assertNotIn("profiles", service, name)

    def test_worker_runs_the_entrypoint_under_an_init_with_a_grace_period(self):
        worker = services()["worker"]
        self.assertEqual(worker["command"], ["python", "-m", "app.worker"])
        self.assertIs(worker["init"], True)  # the #167 watchdog refuses to run as PID 1
        self.assertEqual(worker["stop_grace_period"], "60s")
        self.assertEqual(worker["image"], services()["api"]["image"])
        self.assertEqual(worker["depends_on"], {"index-check": {"condition": "service_completed_successfully"}})
        self.assertNotIn("ports", worker)
        self.assertNotIn("build", worker)

    def test_worker_keeps_the_runtime_hardening(self):
        worker = services()["worker"]
        self.assertIs(worker["read_only"], True)
        self.assertIn("no-new-privileges:true", worker["security_opt"])
        self.assertEqual(worker["cap_drop"], ["ALL"])
        self.assertNotIn("cap_add", worker)
        self.assertEqual(worker["user"], "10001:10001")
        self.assertEqual(worker["restart"], "on-failure:5")
        self.assertEqual(worker["logging"]["driver"], "awslogs")
        self.assertIn("mem_limit", worker)

    def test_the_gemini_key_and_the_jwt_secret_stay_in_separate_files(self):
        all_services = services()
        worker = all_services["worker"]
        self.assertEqual(bind_sources(worker), [WORKER_ENV])
        mount = worker["volumes"][0]
        self.assertEqual((mount["target"], mount["read_only"]), ("/app/.env", True))
        self.assertIs(mount["bind"]["create_host_path"], False)
        for name in ("api", "index-check"):
            self.assertEqual(bind_sources(all_services[name]), [API_ENV], name)

    def test_no_secret_is_passed_through_the_worker_environment(self):
        environment = services()["worker"]["environment"]
        for secret in ("MONGODB_URI", "GEMINI_API_KEY", "JWT_SECRET", "CANDIDATE_ACCESS_HMAC_SECRET"):
            self.assertNotIn(secret, environment)
        self.assertEqual(environment["WORKER_ENABLED"], "${WORKER_ENABLED:-false}")
        for name in ("AI_PROVIDER", "GEMINI_MODEL_ID", "GEMINI_EMBEDDING_MODEL_ID"):
            self.assertEqual(environment[name], f"${{{name}:-}}")
        for name in ("MONGODB_DATABASE", "S3_REGION", "S3_RESUME_BUCKET"):
            self.assertEqual(environment[name], services()["api"]["environment"][name], name)

    def test_examples_document_the_worker_secret_file_without_values(self):
        refs = (STAGING / "worker-secrets.ref.example").read_text(encoding="utf-8")
        self.assertIn("MONGODB_URI=/hiretrack/runtime/worker/", refs)
        self.assertIn("GEMINI_API_KEY=/hiretrack/runtime/worker/", refs)
        self.assertNotIn("JWT_SECRET", refs)
        release = (STAGING / "release.env.example").read_text(encoding="utf-8")
        for name in ("WORKER_ENABLED", "AI_PROVIDER", "GEMINI_MODEL_ID", "GEMINI_EMBEDDING_MODEL_ID"):
            self.assertIn(name, release)
        self.assertNotIn("GEMINI_API_KEY=", release)
        api_refs = (STAGING / "secrets.ref.example").read_text(encoding="utf-8")
        self.assertNotIn("GEMINI_API_KEY", api_refs)

    def test_semantic_matching_non_secret_wiring_keeps_gemini_key_isolated(self):
        all_services = services()
        api_env = all_services["api"]["environment"]
        index_check_env = all_services["index-check"]["environment"]
        worker_env = all_services["worker"]["environment"]

        self.assertEqual(api_env.get("SEMANTIC_MATCHING_ENABLED"), "${SEMANTIC_MATCHING_ENABLED:-false}")
        self.assertEqual(api_env.get("ATLAS_VECTOR_INDEX_NAME"), "${ATLAS_VECTOR_INDEX_NAME:-}")
        self.assertEqual(api_env.get("ATLAS_VECTOR_INDEX_VERSION"), "${ATLAS_VECTOR_INDEX_VERSION:-}")
        self.assertEqual(worker_env.get("ATLAS_VECTOR_INDEX_VERSION"), "${ATLAS_VECTOR_INDEX_VERSION:-}")

        for service_name, env in (("api", api_env), ("index-check", index_check_env), ("worker", worker_env)):
            self.assertNotIn("GEMINI_API_KEY", env, service_name)

        release = (STAGING / "release.env.example").read_text(encoding="utf-8")
        for name in (
            "# SEMANTIC_MATCHING_ENABLED=false",
            "# ATLAS_VECTOR_INDEX_NAME=",
            "# ATLAS_VECTOR_INDEX_VERSION=",
        ):
            self.assertIn(name, release)
        self.assertIn("#100", release)
        self.assertNotIn("GEMINI_API_KEY=", release)


if __name__ == "__main__":
    unittest.main()
