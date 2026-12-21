"""Keep the demo's serving recipe tied to the 0626 listening pool."""

import importlib.util
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest
import soundfile as sf

from crowgpt import region, sample


@pytest.fixture
def worker(monkeypatch):
    # This worker runs in the generator environment. Flask never imports it.
    path = Path(__file__).resolve().parents[2] / "fieldserver" / "worker" / "generate_worker.py"
    spec = importlib.util.spec_from_file_location("generate_worker", path)
    module = importlib.util.module_from_spec(spec)
    with monkeypatch.context() as context:
        context.syspath_prepend(str(path.parent))
        spec.loader.exec_module(module)
    return module


def test_regional_serving_and_retries(worker, monkeypatch, tmp_path):
    assert worker.REGIONS == region.REGIONS
    fake = Mock()
    fake.return_value.device = "cpu"
    fake.return_value.vocabulary = SimpleNamespace(
        channels=["channel-015"], regions=region.REGIONS, call_types=[])
    fake.return_value.audio.side_effect = [np.ones(12000), np.ones(36000), np.ones(48000)]
    monkeypatch.setattr(sample, "Sampler", fake)
    monkeypatch.setattr(worker.secrets, "randbelow", lambda bound: 102)
    store = Mock()
    store.path.return_value = tmp_path / "demo.wav"
    sampler = worker.LazySampler()
    job = dict(id=1, seed=101, model=worker.REGION_MODEL, region="Interior West", call_type=None)
    assert worker.process(job, store, sampler) == 1.5
    assert store.complete.call_args.kwargs["seed"] == 102
    audio, rate = sf.read(store.path.return_value)
    assert rate == 24000 and max(audio) == pytest.approx(0.95, abs=1 / 32768)
    assert worker.process(dict(job, id=2, seed=103, region="South"), store, sampler) == 2
    fake.assert_called_once_with(worker.REGION_CHECKPOINT, decoder_state="finetuned")
    draws = fake.return_value.audio.call_args_list
    assert len(draws) == 3
    for draw, name, seed in zip(draws, ("Interior West", "Interior West", "South"), (101, 102, 103)):
        assert draw.args == ("american-crow",)
        assert draw.kwargs == dict(call_type=None, channel="channel-015", region=name,
                                   temperature=1.1, top_k=200, max_frames=460, seed=seed)


def test_joint_sampler_preserves_both_controls(worker, monkeypatch):
    fake = Mock()
    fake.return_value.device = "cpu"
    fake.return_value.vocabulary = SimpleNamespace(
        channels=["channel-015"], regions=region.REGIONS, call_types=worker.JOINT_TYPES)
    monkeypatch.setattr(sample, "Sampler", fake)
    recipe = worker.RECIPES[worker.JOINT_MODEL]
    lazy = worker.LazySampler()
    for call, place in ((None, "California"), ("call", "California"),
                        ("alarm call", "Utah"), ("alarm call", None)):
        with pytest.raises(ValueError):
            lazy.audio(recipe, call, seed=101, region=place)
    fake.assert_not_called()
    for call in worker.JOINT_TYPES:
        lazy.audio(recipe, call, seed=102, region="California")
        fake.return_value.audio.assert_called_with(
            "american-crow", call_type=call, region="California", channel="channel-015",
            seed=102, temperature=1.1, top_k=200, max_frames=460)
    fake.assert_called_once_with(worker.JOINT_CHECKPOINT, decoder_state="finetuned")
    with pytest.raises(ValueError):
        lazy.audio(worker.RECIPES[worker.REGION_MODEL], "alarm call", seed=102, region="California")


def test_no_silent_fallback_to_an_unconditioned_caw(worker, monkeypatch):
    sampler = worker.LazySampler()
    regional = worker.RECIPES[worker.REGION_MODEL]
    with pytest.raises(ValueError):
        sampler.audio(regional, None, seed=1)
    with pytest.raises(ValueError):
        sampler.audio(worker.RECIPES["crowgpt2"], None, seed=1, region="South")
    fake = Mock()
    monkeypatch.setattr(sample, "Sampler", fake)
    for regions, channels in (([], ["channel-015"]), (region.REGIONS, [])):
        fake.return_value.vocabulary = SimpleNamespace(
            channels=channels, regions=regions, call_types=[])
        with pytest.raises(RuntimeError, match="lacks"):
            sampler.audio(regional, None, seed=1, region="Midwest")
    fake.return_value.audio.assert_not_called()
