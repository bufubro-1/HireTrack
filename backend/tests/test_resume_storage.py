"""AWS adapter behavior against an injected SDK-shaped client, not live S3."""

import io
from datetime import UTC, datetime
from unittest.mock import Mock

import pytest

from app.resume_storage import S3ResumeStore, StorageUnavailable


def test_s3_target_signs_conditional_write_and_checksum():
    sdk = Mock()
    sdk.generate_presigned_url.return_value = (
        "https://synthetic.example.test/signed?X-Amz-Date=20261112T120007Z"
        "&X-Amz-Expires=60"
    )
    target = S3ResumeStore(sdk, "synthetic-private-bucket").create_target(
        "synthetic.pdf", "0" * 64, 60
    )
    params = sdk.generate_presigned_url.call_args.kwargs["Params"]
    assert params["IfNoneMatch"] == target.headers["If-None-Match"] == "*"
    assert params["ChecksumSHA256"] == target.headers["x-amz-checksum-sha256"]
    assert params["ContentType"] == "application/pdf"
    assert target.expires_at == datetime(2026, 11, 12, 12, 1, 7, tzinfo=UTC)


@pytest.mark.parametrize("query", [
    "", "?X-Amz-Date=invalid&X-Amz-Expires=600",
    "?X-Amz-Date=20261112T120007Z&X-Amz-Expires=0",
    "?X-Amz-Date=20261112T120007Z&X-Amz-Expires=60&X-Amz-Expires=600",
])
def test_s3_refuses_unknown_or_ambiguous_signed_expiry(query):
    sdk = Mock()
    sdk.generate_presigned_url.return_value = "https://synthetic.example.test/signed" + query
    with pytest.raises(StorageUnavailable):
        S3ResumeStore(sdk, "synthetic-private-bucket").create_target(
            "synthetic.pdf", "0" * 64, 600
        )


def test_s3_reads_exact_version_and_closes_bounded_stream():
    sdk = Mock()
    sdk.head_object.return_value = {"VersionId": "version-1"}
    body = io.BytesIO(b"%PDF-synthetic")
    sdk.get_object.return_value = {
        "VersionId": "version-1",
        "ContentType": "application/pdf",
        "Body": body,
    }
    store = S3ResumeStore(sdk, "synthetic-private-bucket")
    result = store.read("synthetic.pdf")
    assert result.data == b"%PDF-synthetic" and result.version == "version-1"
    assert body.closed
    sdk.get_object.assert_called_once_with(
        Bucket="synthetic-private-bucket", Key="synthetic.pdf", VersionId="version-1"
    )
    store.delete("synthetic.pdf", "version-1")
    sdk.delete_object.assert_called_once_with(
        Bucket="synthetic-private-bucket", Key="synthetic.pdf", VersionId="version-1"
    )


@pytest.mark.parametrize("version", [None, "null", ""])
def test_s3_refuses_unversioned_objects(version):
    sdk = Mock()
    sdk.head_object.return_value = {"VersionId": version}
    with pytest.raises(StorageUnavailable):
        S3ResumeStore(sdk, "synthetic-private-bucket").read("synthetic.pdf")
    sdk.get_object.assert_not_called()


def test_s3_masks_provider_failure():
    sdk = Mock()
    sdk.head_object.side_effect = RuntimeError("synthetic-private-provider-detail")
    with pytest.raises(StorageUnavailable) as error:
        S3ResumeStore(sdk, "synthetic-private-bucket").read("synthetic.pdf")
    assert "synthetic-private-provider-detail" not in str(error.value)
