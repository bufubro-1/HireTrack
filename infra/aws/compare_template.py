"""Compare the template a change set holds with the reviewed template file (#90).

Usage: python infra/aws/compare_template.py REVIEWED RETURNED

REVIEWED is the file extracted from the reviewed commit; RETURNED is the TemplateBody that
`aws cloudformation get-template --change-set-name <id>` returns. Prints the reviewed file's
SHA-256 and MATCH or MISMATCH, and exits 1 on MISMATCH. Only line endings and trailing newlines
are normalized, so any policy-body change is a mismatch even with the same resource type and
parameters. Prints no template content.
"""

import hashlib
import sys
from pathlib import Path


def normalized(path: str) -> bytes:
    return Path(path).read_bytes().replace(b"\r\n", b"\n").rstrip(b"\n") + b"\n"


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("Usage: python infra/aws/compare_template.py REVIEWED RETURNED", file=sys.stderr)
        return 2
    reviewed, returned = (normalized(path) for path in argv)
    print("Reviewed template SHA-256:", hashlib.sha256(reviewed).hexdigest())
    if reviewed == returned:
        print("Template: MATCH")
        return 0
    print("Template: MISMATCH")
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
