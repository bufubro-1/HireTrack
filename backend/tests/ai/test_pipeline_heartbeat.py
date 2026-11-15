"""DEL-03-02: the pipeline calls a heartbeat before each stage so a worker can renew its lease."""

import pytest

from app.ai.pipeline import LeaseLost
from app.ai.provider import MockProvider
from tests.ai.test_pipeline import profile, run


class Counting(MockProvider):
    def __init__(self):
        super().__init__(profile(["python", "fastapi"]))
        self.calls = []

    def extract_profile(self, masked_text):
        self.calls.append("profile")
        return super().extract_profile(masked_text)

    def assess(self, profile_, required, preferred):
        self.calls.append("assess")
        return super().assess(profile_, required, preferred)


def test_heartbeat_runs_before_every_stage_including_embedding():
    beats = []
    result, _ = run(provider=Counting(), heartbeat=lambda: beats.append(1) or True, embedder=lambda p: [0.1])
    assert result.processing_status == "completed"
    assert len(beats) == 4  # extraction, profile, assessment, embedding


def test_without_a_heartbeat_nothing_changes():
    result, _ = run(provider=Counting())
    assert result.processing_status == "completed"


@pytest.mark.parametrize("lost_at", [1, 2, 3])
def test_a_lost_lease_stops_the_run_before_the_next_stage(lost_at):
    provider, beats = Counting(), []

    def heartbeat():
        beats.append(1)
        return len(beats) < lost_at

    with pytest.raises(LeaseLost):
        run(provider=provider, heartbeat=heartbeat)
    expected = {1: [], 2: [], 3: ["profile"]}[lost_at]  # stage 1 never calls the provider
    assert provider.calls == expected
