"""Offline checks for compare_template.py (#90): a changed policy body must not pass.

Synthetic variants of notification-sender.yml only; no AWS call.
"""

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

AWS_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AWS_DIR))

import compare_template  # noqa: E402

# LF as in the Git blob; a Windows checkout may hold CRLF.
TEMPLATE = (AWS_DIR / "notification-sender.yml").read_bytes().replace(b"\r\n", b"\n")


class CompareTemplateTest(unittest.TestCase):
    def compare(self, returned: bytes) -> tuple[int, str]:
        with tempfile.TemporaryDirectory() as work:
            reviewed_path, returned_path = Path(work, "reviewed.yml"), Path(work, "returned.yml")
            reviewed_path.write_bytes(TEMPLATE)
            returned_path.write_bytes(returned)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = compare_template.main([str(reviewed_path), str(returned_path)])
        return code, out.getvalue()

    def test_identical_template_matches(self):
        code, out = self.compare(TEMPLATE)
        self.assertEqual(code, 0)
        self.assertIn("Template: MATCH", out)

    def test_line_endings_and_trailing_newlines_are_not_a_difference(self):
        code, _ = self.compare(TEMPLATE.replace(b"\n", b"\r\n") + b"\r\n\r\n")
        self.assertEqual(code, 0)

    def test_policy_body_change_with_same_type_and_parameters_is_rejected(self):
        variants = {
            "extra action": TEMPLATE.replace(
                b"Action: 'ses:SendEmail'", b"Action: ['ses:SendEmail', 'ses:SendRawEmail']"
            ),
            "dropped condition": TEMPLATE.replace(b"                'ses:ApiVersion': '1'\n", b""),
            "wildcard identity": TEMPLATE.replace(b"identity/${SenderEmail}", b"identity/*"),
            "dropped recipient condition": TEMPLATE.replace(
                b"              ForAllValues:StringEquals:\n"
                b"                'ses:Recipients': !Ref SandboxRecipientEmail\n",
                b"",
            ),
        }
        head = TEMPLATE.split(b"Resources:")[0]
        for name, variant in variants.items():
            with self.subTest(name):
                self.assertNotEqual(variant, TEMPLATE)
                # Same parameters and the same single resource type: only the policy differs.
                self.assertEqual(variant.split(b"Resources:")[0], head)
                self.assertEqual(variant.count(b"Type: AWS::IAM::ManagedPolicy"), 1)
                code, out = self.compare(variant)
                self.assertEqual(code, 1)
                self.assertIn("Template: MISMATCH", out)
                self.assertNotIn("ses:", out)

    def test_wrong_argument_count_is_refused(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(compare_template.main([]), 2)


if __name__ == "__main__":
    unittest.main()
