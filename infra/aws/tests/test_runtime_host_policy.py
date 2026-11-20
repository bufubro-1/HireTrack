"""Offline resource-scope regressions for the host logging policy (#144).

These checks render the template's ARN with synthetic CloudFormation values.
They check resource matching, not live IAM enforcement or stack validity.
"""

import fnmatch
import re
import unittest
from pathlib import Path

import yaml


class CloudFormationLoader(yaml.SafeLoader):
    """Preserve short-form intrinsic tags without executing the template."""


def _intrinsic(loader, tag, node):
    if isinstance(node, yaml.ScalarNode):
        value = loader.construct_scalar(node)
    elif isinstance(node, yaml.SequenceNode):
        value = loader.construct_sequence(node)
    else:
        value = loader.construct_mapping(node)
    return {tag: value}


CloudFormationLoader.add_multi_constructor("!", _intrinsic)


class RuntimeHostLoggingPolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        template_path = Path(__file__).resolve().parents[1] / "runtime-host.yml"
        template = yaml.load(template_path.read_text(), Loader=CloudFormationLoader)
        statements = template["Resources"]["RuntimeHostPolicy"]["Properties"][
            "PolicyDocument"
        ]["Statement"]
        cls.statement = next(
            item for item in statements if item["Sid"] == "WriteHostLogs"
        )
        # Ref returns the group name; GetAtt Arn includes the trailing :*.
        cls.values = {
            "AWS::Partition": "aws",
            "AWS::Region": "eu-north-1",
            "AWS::AccountId": "123456789012",
            "RuntimeLogs": "synthetic-runtime",
            "RuntimeLogs.Arn": (
                "arn:aws:logs:eu-north-1:123456789012:log-group:synthetic-runtime:*"
            ),
        }

    def _allows(self, action, resource):
        statement = self.statement
        if statement["Effect"] != "Allow" or action not in statement["Action"]:
            return False
        configured = statement["Resource"]
        if isinstance(configured, dict):
            configured = re.sub(
                r"\$\{([^}]+)\}",
                lambda match: self.values[match[1]],
                configured["Sub"],
            )
        return fnmatch.fnmatchcase(resource, configured)

    def test_allows_api_and_worker_log_streams(self):
        for action in ("logs:CreateLogStream", "logs:PutLogEvents"):
            for stream in ("api", "worker"):
                with self.subTest(action=action, stream=stream):
                    self.assertTrue(
                        self._allows(
                            action,
                            "arn:aws:logs:eu-north-1:123456789012:"
                            f"log-group:synthetic-runtime:log-stream:{stream}",
                        )
                    )

    def test_denies_streams_outside_the_host_log_group(self):
        resources = (
            "arn:aws:logs:eu-north-1:123456789012:log-group:synthetic-runtime-other:log-stream:api",
            "arn:aws:logs:eu-north-1:210987654321:log-group:synthetic-runtime:log-stream:api",
            "arn:aws:logs:us-east-1:123456789012:log-group:synthetic-runtime:log-stream:api",
        )
        for action in ("logs:CreateLogStream", "logs:PutLogEvents"):
            for resource in resources:
                with self.subTest(action=action, resource=resource):
                    self.assertFalse(self._allows(action, resource))


if __name__ == "__main__":
    unittest.main()
