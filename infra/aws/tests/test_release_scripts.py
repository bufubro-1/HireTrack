"""Offline behaviour tests for the staging release scripts (DEPLOY-GAP-01, #102).

They run the actual SSM document commands and workflow steps with bash in a
temporary synthetic repository and host directory. `aws`, `gh` and `sleep`
are replaced by stubs; nothing reaches AWS or GitHub.
"""

import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import yaml

from test_deploy_role_policy import ROOT, CloudFormationLoader, _render

BASH = shutil.which("bash")
API_DIGEST = "sha256:" + "a" * 64
WEB_DIGEST = "sha256:" + "b" * 64
HOST_FILES = {
    "compose.staging.yaml": "services: {}\n",
    "compose.https.yaml": "services: {}\n",
    "deploy/staging/Caddyfile": "synthetic\n",
    "deploy/staging/start.sh": "echo started > deploy/staging/started.marker\n",
}
STUBS = {
    # gh: CI result for ci.yml; FAKE_RUNS lists the matching deploy-staging.yml run ids
    # and FAKE_DEPLOYED is the count of succeeded deploy jobs per run. Calls are logged.
    "gh": (
        'echo "$*" >> "$FAKE_GH_LOG"\n'
        'case "$*" in *ci.yml*) echo 1 ;; *deploy-staging.yml/runs*) for id in ${FAKE_RUNS:-}; do echo "$id"; done ;;\n'
        '  */jobs*) echo "${FAKE_DEPLOYED:-0}" ;; esac\n'
    ),
    # aws: an image exists only in the repositories listed in FAKE_TAGGED.
    "aws": (
        'echo "$*" >> "$FAKE_LOG"\n'
        'case "$1 $2" in\n'
        '  "ecr describe-images") repo=$4\n'
        '    case " $FAKE_TAGGED " in *" $repo "*) [ "$repo" = synthetic/api ] && echo "$FAKE_API" || echo "$FAKE_WEB" ;;\n'
        '      *) echo "ImageNotFoundException" >&2; exit 254 ;; esac ;;\n'
        '  "ssm send-command") echo cmd-0123 ;;\n'
        '  "ssm get-command-invocation") case "$*" in *--query\\ Status*) echo Success ;; *) echo ok ;; esac ;;\n'
        "esac\n"
    ),
    "sleep": "exit 0\n",
}


def _run(script, cwd, env):
    return subprocess.run(
        [BASH, "-c", script], cwd=cwd, env=env, capture_output=True, text=True, timeout=60
    )


def _outputs(path):
    text = Path(path).read_text() if Path(path).exists() else ""
    return dict(line.split("=", 1) for line in text.splitlines() if "=" in line)


@unittest.skipUnless(BASH, "bash is required")
class ReleaseScriptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        workflow = yaml.safe_load((ROOT / ".github" / "workflows" / "deploy-staging.yml").read_text())
        cls.workflow = workflow
        cls.steps = {step["id"]: step["run"] for step in workflow["jobs"]["deploy"]["steps"] if "id" in step}
        template = yaml.load((ROOT / "infra" / "aws" / "deploy-role.yml").read_text(), Loader=CloudFormationLoader)
        document = template["Resources"]["ReleaseDocument"]["Properties"]["Content"]
        cls.commands = [_render(line) for line in document["mainSteps"][0]["inputs"]["runCommand"]]

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.repo = self.tmp / "repo"
        self.bin = self.tmp / "bin"
        self.bin.mkdir()
        for name, body in STUBS.items():
            stub = self.bin / name
            stub.write_text("#!/usr/bin/env bash\n" + body, newline="\n")
            stub.chmod(0o755)
        self.repo.mkdir()
        self._write(self.repo, HOST_FILES)
        git = ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "core.autocrlf=false"]
        subprocess.run(git + ["init", "-q"], cwd=self.repo, check=True)
        subprocess.run(git + ["add", "."], cwd=self.repo, check=True)
        subprocess.run(git + ["commit", "-qm", "release"], cwd=self.repo, check=True)
        self.release_sha = self._head()
        (self.repo / "README").write_text("later\n", newline="\n")
        subprocess.run(git + ["add", "README"], cwd=self.repo, check=True)
        subprocess.run(git + ["commit", "-qm", "later"], cwd=self.repo, check=True)
        self.head_sha = self._head()
        self.env = dict(
            os.environ,
            PATH=f"{self.bin}{os.pathsep}{os.environ['PATH']}",
            GITHUB_OUTPUT=str(self.tmp / "out"),
            GITHUB_SHA=self.head_sha,
            GITHUB_REPOSITORY="example/repo",
            RUNNER_TEMP=str(self.tmp),
            DEPLOY_ROLE_ARN="arn:aws:iam::123456789012:role/synthetic",
            INSTANCE_ID="i-0123456789abcdef0",
            HOST_FILES_SHA=self.release_sha,
            INPUT_ROLLBACK_SHA="",
            API_REPOSITORY="synthetic/api",
            WEB_REPOSITORY="synthetic/web",
            RELEASE_DOCUMENT="HireTrack-StagingRelease",
            FAKE_LOG=str(self.tmp / "aws.log"),
            FAKE_GH_LOG=str(self.tmp / "gh.log"),
            FAKE_API=API_DIGEST,
            FAKE_WEB=WEB_DIGEST,
            FAKE_TAGGED="synthetic/api synthetic/web",
        )

    def _head(self):
        return subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=self.repo, check=True, capture_output=True, text=True
        ).stdout.strip()

    @staticmethod
    def _write(base, files):
        for name, body in files.items():
            path = base / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(body, newline="\n")

    def _plan(self, **env):
        result = _run(self.steps["plan"], self.repo, dict(self.env, **env))
        return result, _outputs(self.env["GITHUB_OUTPUT"])

    def _host(self, extra=None, drop=None):
        host = self.tmp / "host"
        self._write(host, HOST_FILES)
        self._write(host, {"deploy/staging/release.env": "HIRETRACK_API_IMAGE=old\n",
                           "deploy/staging/secrets.ref": "synthetic\n", **(extra or {})})
        if drop:
            (host / drop).unlink()
        return host

    def _release_on_host(self, host, digest):
        values = {"SourceSha": self.release_sha, "DispatchSha": self.head_sha,
                  "HostFilesDigest": digest, "ApiDigest": API_DIGEST, "WebDigest": WEB_DIGEST}
        script = "\n".join(self.commands).replace("cd /opt/hiretrack", f"cd '{host.as_posix()}'")
        script = script.replace("\ndeploy/staging/start.sh\n", "\nbash deploy/staging/start.sh\n")
        script = re.sub(r"\{\{ (\w+) \}\}", lambda match: values[match[1]], script)
        return _run(script, host, self.env)

    def test_plan_digest_matches_an_identical_host_and_the_release_succeeds(self):
        result, out = self._plan()
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertEqual((out["mode"], out["source"]), ("build", self.head_sha))
        host = self._host()
        released = self._release_on_host(host, out["host_digest"])
        self.assertEqual(released.returncode, 0, released.stderr)
        self.assertTrue((host / "deploy/staging/started.marker").exists())
        self.assertIn(API_DIGEST, (host / "deploy/staging/release.env").read_text())
        self.assertEqual((host / "deploy/staging/DEPLOYED_SHA").read_text().strip(), self.release_sha)

    def test_changed_extra_or_missing_host_file_stops_before_release_env(self):
        _, out = self._plan()
        cases = {
            "locally modified": dict(extra={"deploy/staging/Caddyfile": "edited\n"}),
            "stale extra file": dict(extra={"deploy/staging/old-start.sh": "echo stale\n"}),
            "missing file": dict(drop="compose.https.yaml"),
        }
        for label, change in cases.items():
            with self.subTest(case=label):
                host = self._host(**change)
                released = self._release_on_host(host, out["host_digest"])
                self.assertNotEqual(released.returncode, 0)
                self.assertEqual((host / "deploy/staging/release.env").read_text(), "HIRETRACK_API_IMAGE=old\n")
                self.assertFalse((host / "deploy/staging/release.env.previous").exists())
                self.assertFalse((host / "deploy/staging/started.marker").exists())
                shutil.rmtree(host)

    def test_rollback_requires_an_earlier_successful_release(self):
        released = dict(FAKE_RUNS="101", FAKE_DEPLOYED="1")
        for label, env in {
            "never released": dict(INPUT_ROLLBACK_SHA=self.release_sha, FAKE_RUNS=""),
            "deploy job skipped or failed": dict(INPUT_ROLLBACK_SHA=self.release_sha, FAKE_RUNS="101 102",
                                                 FAKE_DEPLOYED="0"),
            "malformed run id": dict(INPUT_ROLLBACK_SHA=self.release_sha, FAKE_RUNS="101;x", FAKE_DEPLOYED="1"),
            "not a full sha": dict(INPUT_ROLLBACK_SHA=self.release_sha[:12], **released),
            "not on main": dict(INPUT_ROLLBACK_SHA="f" * 40, **released),
        }.items():
            with self.subTest(case=label):
                result, out = self._plan(**env)
                self.assertNotEqual(result.returncode, 0)
                self.assertNotIn("mode", out)

    def test_rollback_lookup_accepts_only_main_dispatches_whose_deploy_job_succeeded(self):
        result, _ = self._plan(INPUT_ROLLBACK_SHA=self.release_sha, FAKE_RUNS="101", FAKE_DEPLOYED="1")
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        calls = Path(self.env["FAKE_GH_LOG"]).read_text().splitlines()
        runs = next(call for call in calls if "deploy-staging.yml/runs" in call)
        self.assertIn("branch=main&event=workflow_dispatch&status=success", runs)
        self.assertIn('.head_branch == "main" and .event == "workflow_dispatch"', runs)
        jobs = next(call for call in calls if "/jobs" in call)
        self.assertIn("actions/runs/101/jobs", jobs)
        self.assertIn('.name == "Build and release to the staging host" and .conclusion == "success"', jobs)
        self.assertEqual(self.workflow["jobs"]["deploy"]["name"], "Build and release to the staging host")

    def test_rollback_to_a_different_source_records_both_shas(self):
        result, out = self._plan(INPUT_ROLLBACK_SHA=self.release_sha, FAKE_RUNS="101", FAKE_DEPLOYED="1")
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertEqual((out["mode"], out["source"]), ("rollback", self.release_sha))
        env = dict(self.env, MODE="rollback", SOURCE_SHA=self.release_sha)
        images = _run(self.steps["images"], self.repo, env)
        self.assertEqual(images.returncode, 0, images.stderr + images.stdout)
        out = _outputs(self.env["GITHUB_OUTPUT"])
        self.assertEqual((out["api"], out["web"]), (API_DIGEST, WEB_DIGEST))
        env.update(HOST_DIGEST=out["host_digest"], API_DIGEST=API_DIGEST, WEB_DIGEST=WEB_DIGEST)
        if not shutil.which("jq"):
            self.skipTest("jq builds the SSM parameters; it is preinstalled on GitHub-hosted runners")
        release = _run(self.steps["release"], self.repo, env)
        self.assertEqual(release.returncode, 0, release.stderr + release.stdout)
        sent = next(line for line in Path(self.env["FAKE_LOG"]).read_text().splitlines() if "send-command" in line)
        self.assertIn(f'"SourceSha":["{self.release_sha}"]', sent)
        self.assertIn(f'"DispatchSha":["{self.head_sha}"]', sent)
        self.assertNotEqual(self.release_sha, self.head_sha)

    def test_rollback_with_an_image_missing_from_one_repository_fails(self):
        env = dict(self.env, MODE="rollback", SOURCE_SHA=self.release_sha, FAKE_TAGGED="synthetic/api")
        images = _run(self.steps["images"], self.repo, env)
        self.assertEqual(images.returncode, 3)
        self.assertNotIn("web=", _outputs(self.env["GITHUB_OUTPUT"]))

    def test_run_title_matches_the_rollback_lookup(self):
        self.assertEqual(self.workflow["run-name"], "Staging release ${{ inputs.rollback_sha || github.sha }}")
        self.assertIn('select(.display_title == \\"Staging release $INPUT_ROLLBACK_SHA\\" and', self.steps["plan"])


if __name__ == "__main__":
    unittest.main()
