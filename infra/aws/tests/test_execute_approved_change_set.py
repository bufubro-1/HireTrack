"""Offline checks for execute-approved-change-set.sh (#90): only the approved ID is executed.

A stub `aws` on PATH records its arguments; no AWS call is made. Synthetic IDs only.
"""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "execute-approved-change-set.sh"
BASH = shutil.which("bash")
CS_ID = "arn:aws:cloudformation:eu-north-1:000000000000:changeSet/create-90-synthetic/1111"
OTHER_ID = "arn:aws:cloudformation:eu-north-1:000000000000:changeSet/create-90-synthetic/2222"


@unittest.skipUnless(BASH, "bash is required")
class ExecuteApprovedChangeSetTest(unittest.TestCase):
    def run_gate(self, *args: str) -> tuple[int, str, list[str]]:
        with tempfile.TemporaryDirectory() as work:
            log = Path(work, "aws.log")
            stub = Path(work, "aws")
            stub.write_text('#!/usr/bin/env bash\necho "$*" >>"$AWS_STUB_LOG"\n', newline="\n")
            stub.chmod(0o755)
            env = dict(os.environ, AWS_STUB_LOG=log.as_posix())
            env["PATH"] = work + os.pathsep + env["PATH"]
            result = subprocess.run(
                [BASH, SCRIPT.as_posix(), *args],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            calls = log.read_text().splitlines() if log.exists() else []
        return result.returncode, result.stdout, calls

    def test_matching_id_executes_once(self):
        code, out, calls = self.run_gate(CS_ID, CS_ID)
        self.assertEqual(code, 0)
        self.assertIn("Change set: APPROVED ID", out)
        self.assertEqual(
            calls,
            [f"cloudformation execute-change-set --region eu-north-1 --change-set-name {CS_ID}"],
        )

    def test_other_id_is_refused_without_execute(self):
        code, out, calls = self.run_gate(CS_ID, OTHER_ID)
        self.assertNotEqual(code, 0)
        self.assertIn("Change set: OTHER ID", out)
        self.assertEqual(calls, [])

    def test_empty_or_missing_approved_id_is_refused_without_execute(self):
        for args in [(CS_ID, ""), (CS_ID,), ("", ""), ()]:
            with self.subTest(args=args):
                code, out, calls = self.run_gate(*args)
                self.assertNotEqual(code, 0)
                self.assertIn("Change set: OTHER ID", out)
                self.assertEqual(calls, [])


if __name__ == "__main__":
    unittest.main()
