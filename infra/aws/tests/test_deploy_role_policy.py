"""Offline regressions for the staging deploy role and workflow (DEPLOY-GAP-01, #102).

These checks read the template and workflow with synthetic CloudFormation
values. They check trust conditions, resource matching and input patterns, not
live IAM, OIDC or SSM enforcement.
"""

import fnmatch
import re
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
VALUES = {
    "AWS::Partition": "aws",
    "AWS::Region": "eu-north-1",
    "AWS::AccountId": "123456789012",
    "ApiRepositoryName": "synthetic/api",
    "WebRepositoryName": "synthetic/web",
    "RuntimeInstanceId": "i-0123456789abcdef0",
    "ReleaseDocument": "HireTrack-StagingRelease",
}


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


def _render(value):
    if isinstance(value, dict):
        value = value["Sub"]
    return re.sub(r"\$\{([^}]+)\}", lambda match: VALUES[match[1]], value)


class DeployRoleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = ROOT / "infra" / "aws" / "deploy-role.yml"
        cls.template = yaml.load(path.read_text(), Loader=CloudFormationLoader)
        resources = cls.template["Resources"]
        cls.trust = resources["DeployRole"]["Properties"]["AssumeRolePolicyDocument"]["Statement"]
        cls.statements = resources["DeployPolicy"]["Properties"]["PolicyDocument"]["Statement"]
        cls.document = resources["ReleaseDocument"]["Properties"]

    def _allows(self, action, resource):
        for statement in self.statements:
            if statement["Effect"] == "Allow" and action in statement["Action"]:
                resources = statement["Resource"]
                resources = resources if isinstance(resources, list) else [resources]
                if any(fnmatch.fnmatchcase(resource, _render(item)) for item in resources):
                    return True
        return False

    def test_trust_requires_the_exact_audience_and_subject(self):
        self.assertEqual(len(self.trust), 1)
        statement = self.trust[0]
        self.assertEqual(statement["Action"], "sts:AssumeRoleWithWebIdentity")
        self.assertEqual(list(statement["Principal"]), ["Federated"])
        self.assertEqual(list(statement["Condition"]), ["StringEquals"])
        self.assertEqual(
            statement["Condition"]["StringEquals"],
            {
                "token.actions.githubusercontent.com:aud": "sts.amazonaws.com",
                "token.actions.githubusercontent.com:sub": {"Ref": "GitHubOidcSubject"},
            },
        )

    def test_subject_parameter_requires_hiretrack_staging_and_main(self):
        pattern = self.template["Parameters"]["GitHubOidcSubject"]["AllowedPattern"]
        accepted = (
            "repo:bufubro-1@232330915/HireTrack@1387626402:environment:staging:ref:refs/heads/main",
            "repo:bufubro-1/HireTrack:environment:staging:ref:refs/heads/main",
        )
        rejected = (
            # Another repository, by name or by immutable IDs.
            "repo:someone/other:environment:staging:ref:refs/heads/main",
            "repo:bufubro-1/HireTrack-fork:environment:staging:ref:refs/heads/main",
            "repo:bufubro-1@232330915/Other@999:environment:staging:ref:refs/heads/main",
            "repo:bufubro-1@1/HireTrack@1387626402:environment:staging:ref:refs/heads/main",
            # No ref: the default template, which any branch the environment allows matches.
            "repo:bufubro-1@232330915/HireTrack@1387626402:environment:staging",
            "repo:bufubro-1/HireTrack:environment:staging",
            "repo:*:environment:staging",
            "repo:bufubro-1/HireTrack:*",
            "repo:bufubro-1/HireTrack:environment:production",
            "repo:bufubro-1/HireTrack:environment:staging:ref:refs/heads/feature",
            "repo:bufubro-1/HireTrack:ref:refs/heads/main",
            "repo:bufubro-1/HireTrack:pull_request",
        )
        for subject in accepted:
            with self.subTest(subject=subject):
                self.assertIsNotNone(re.search(pattern, subject))
        for subject in rejected:
            with self.subTest(subject=subject):
                self.assertIsNone(re.search(pattern, subject))

    def test_wildcard_resources_only_where_aws_defines_no_resource_type(self):
        wildcard = sorted(
            action
            for statement in self.statements
            if statement["Resource"] == "*"
            for action in statement["Action"]
        )
        self.assertEqual(wildcard, ["ecr:GetAuthorizationToken", "ssm:GetCommandInvocation"])

    def test_no_privilege_outside_push_and_release(self):
        actions = {action for statement in self.statements for action in statement["Action"]}
        for forbidden in (
            "iam:PassRole", "ssm:GetParameter", "ssm:GetParameters", "ssm:StartSession",
            "ssm:UpdateDocument", "ec2:StartInstances", "ecr:BatchDeleteImage", "s3:GetObject",
        ):
            with self.subTest(action=forbidden):
                self.assertNotIn(forbidden, actions)
        self.assertFalse(any("*" in action for action in actions))

    def test_send_command_reaches_only_the_release_document_and_the_runtime_host(self):
        ssm = "arn:aws:ssm:eu-north-1:123456789012:document/"
        ec2 = "arn:aws:ec2:eu-north-1:123456789012:instance/"
        self.assertTrue(self._allows("ssm:SendCommand", ssm + "HireTrack-StagingRelease"))
        self.assertTrue(self._allows("ssm:SendCommand", ec2 + "i-0123456789abcdef0"))
        for resource in (
            "arn:aws:ssm:eu-north-1::document/AWS-RunShellScript",
            ssm + "HireTrack-StagingRelease-other",
            ec2 + "i-0fffffffffffffff0",
            "arn:aws:ec2:us-east-1:123456789012:instance/i-0123456789abcdef0",
        ):
            with self.subTest(resource=resource):
                self.assertFalse(self._allows("ssm:SendCommand", resource))

    def test_push_reaches_only_the_two_repositories(self):
        ecr = "arn:aws:ecr:eu-north-1:123456789012:repository/"
        for repository in ("synthetic/api", "synthetic/web"):
            with self.subTest(repository=repository):
                self.assertTrue(self._allows("ecr:PutImage", ecr + repository))
        for repository in ("synthetic/other", "synthetic/api-copy"):
            with self.subTest(repository=repository):
                self.assertFalse(self._allows("ecr:PutImage", ecr + repository))

    def test_document_parameters_reject_shell_text(self):
        parameters = self.document["Content"]["parameters"]
        self.assertEqual(
            sorted(parameters),
            ["ApiDigest", "DispatchSha", "DispatchedAt", "HostFilesDigest", "SourceSha", "WebDigest"],
        )
        digest = "sha256:" + "a" * 64
        cases = {
            "SourceSha": ("c" * 40, ("c" * 39, "c" * 40 + ";reboot", "$(id)", "C" * 40)),
            "DispatchSha": ("d" * 40, ("d" * 41, "' ; id ; '", "")),
            "HostFilesDigest": ("e" * 64, ("e" * 63, "e" * 64 + "\nid", "sha256:" + "e" * 64)),
            "ApiDigest": (digest, (digest + "';reboot;'", "sha256:" + "A" * 64, "latest")),
            "WebDigest": (digest, (digest + " x", "sha256:" + "a" * 63, "")),
            "DispatchedAt": ("1795000000", ("179500000", "1795000000;id", "-1", "")),
        }
        for name, (valid, invalid) in cases.items():
            pattern = parameters[name]["allowedPattern"]
            with self.subTest(parameter=name, value=valid):
                self.assertIsNotNone(re.search(pattern, valid))
            for value in invalid:
                with self.subTest(parameter=name, value=value):
                    self.assertIsNone(re.search(pattern, value))


class DeployWorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = ROOT / ".github" / "workflows" / "deploy-staging.yml"
        cls.text = path.read_text()
        cls.workflow = yaml.safe_load(cls.text)
        cls.job = cls.workflow["jobs"]["deploy"]

    def test_manual_dispatch_only(self):
        triggers = self.workflow.get("on", self.workflow.get(True))  # PyYAML reads `on` as True
        self.assertEqual(list(triggers), ["workflow_dispatch"])

    def test_token_permissions_are_scoped_to_the_deploy_job(self):
        self.assertEqual(self.workflow["permissions"], {"contents": "read"})
        self.assertEqual(self.job["permissions"], {"contents": "read", "actions": "read", "id-token": "write"})
        self.assertEqual(self.job["environment"], "staging")
        self.assertEqual(self.job["if"], "github.ref == 'refs/heads/main'")

    def test_actions_are_pinned_to_commits(self):
        uses = [step["uses"] for step in self.job["steps"] if "uses" in step]
        self.assertTrue(uses)
        for reference in uses:
            with self.subTest(uses=reference):
                self.assertRegex(reference, r"^[\w.-]+/[\w.-]+@[0-9a-f]{40}$")

    def test_no_stored_cloud_credentials_or_instance_start(self):
        self.assertNotIn("secrets.", self.text)
        self.assertNotIn("start-instances", self.text)

    def test_workflow_sends_the_template_document(self):
        template = yaml.load(
            (ROOT / "infra" / "aws" / "deploy-role.yml").read_text(), Loader=CloudFormationLoader
        )
        name = template["Resources"]["ReleaseDocument"]["Properties"]["Name"]
        self.assertEqual(self.workflow["env"]["RELEASE_DOCUMENT"], name)


if __name__ == "__main__":
    unittest.main()
