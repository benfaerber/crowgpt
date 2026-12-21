"""The channel and region splices must leave every stored prefix usable."""

import itertools
import json
import sqlite3

import numpy as np
import pytest
import torch

from crowgpt.channel import ChannelBuckets
from crowgpt.model import LegalMask
from crowgpt.region import REGIONS, SPECIES, UNKNOWN, Regions, region
from crowgpt.sample import Sampler
from crowgpt.tokens import N_UNIT_BUCKETS, TokenDataset, Vocabulary
from crowgpt.train import Batcher, Trainer


@pytest.mark.parametrize("lat,lng,expected", [
    (35, -115, "California"), (41.99, -121, "California"),
    (42, -122, "Pacific Northwest"), (42, -121, "Interior West"),
    (40.76, -111.89, "Interior West"), (36, -114.5, "Interior West"),
    (37, -102, "Midwest"), (35, -102, "South"), (37, -83, "Northeast"),
    (40, None, UNKNOWN), ("", -122, UNKNOWN), (42, "nan", UNKNOWN),
    (0, 0, UNKNOWN), (73, -114, UNKNOWN), (33, -171, UNKNOWN),
])
def test_boundaries(lat, lng, expected):
    assert region(lat, lng) == expected


def test_catalogue_lookup_and_cli(tmp_path):
    from crowgpt.cli import main

    path = tmp_path / "catalogue.db"
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE recordings (id, source_ref, slug, lat, lng, raw)")
        db.executemany("INSERT INTO recordings VALUES (?, ?, ?, ?, ?, ?)", [
            (1, "101", SPECIES, "40", None, '{"lon":"-111"}'),
            (2, "102", "rook", 40, -111, None),
            (3, "103", SPECIES, 40, None, "bad"),
            (4, "104", SPECIES, 40, -72, '{"lon":"-111"}'),
            (5, "105", SPECIES, None, -121, None),
            (6, "106", SPECIES, 40, -112, None),
            (7, "106", SPECIES, 40, -73, None),
        ])
    out = tmp_path / "regions.json"
    main(["regions", "--database", str(path), "--out", str(out)])
    places = Regions.load(out)
    assert places.names == (*REGIONS, UNKNOWN)
    assert places.assign(101) == "Interior West"
    assert places.assign("104") == "Northeast"
    assert places.assign("101", "rook") == UNKNOWN
    assert all(places.assign(x) == UNKNOWN for x in ["1", "102", "103", "105", "106", "absent"])
    with pytest.raises(ValueError):
        Regions({"foo": "Utah"})


def token_files(path, calls, units):
    vocab = Vocabulary(2, [SPECIES, "rook"], calls, n_unit_buckets=units)
    manifest = dict(n_codebooks=2, species=vocab.species, call_types=calls, n_unit_buckets=units,
                    prefix_len=vocab.prefix_len, vocab_size=vocab.size)
    (path / "manifest.json").write_text(json.dumps(manifest))
    flat, records = [], []
    for i, slug in enumerate(vocab.species):
        prefix = [vocab.species_token(slug)]
        if calls:
            prefix.append(vocab.calltype_token(calls[i]))
        if units:
            prefix.append(vocab.unit_token(3))
        seq = prefix + [vocab.duration_token(1.0), 7, 1029] + [4, 1033] * i + [vocab.eos]
        records.append(dict(species=slug, recording_id="a", start=len(flat),
                            length=len(seq), group_key=slug, canonical=True))
        flat.extend(seq)
    for split in ("train", "val"):
        np.asarray(flat, dtype=np.uint16).tofile(path / f"{split}.u16")
        (path / f"{split}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in records))
    return vocab


def microphones():
    return ChannelBuckets(centroids=np.zeros((3, 2)), mapping={"a": "channel-002"})


@pytest.mark.parametrize("place,call", [("Interior West", None), ("California", "alarm call")])
def test_cli_trains_and_pins_both_recording_properties(tmp_path, monkeypatch, place, call):
    from crowgpt.cli import main

    monkeypatch.setenv("PROGRESS_DIR", str(tmp_path / "progress"))
    monkeypatch.setenv("CROWGPT_ALLOW_CPU", "1")
    monkeypatch.setattr(torch.cuda, "is_available", lambda: False)
    token_files(tmp_path, (call, UNKNOWN) if call else (), N_UNIT_BUCKETS)
    places = Regions({"a": place}).save(tmp_path / "regions.json")
    mics = microphones().save(tmp_path / "channels.json")
    model = tmp_path / "model"
    main(["train", "--token-dir", str(tmp_path), "--out", str(model),
          "--channels", str(mics), "--regions", str(places), "--steps", "1",
          "--n-embd", "16", "--n-layer", "1", "--batch-size", "2"])

    # Keep the actual checkpoint reader, prefix builder, writer and CLI.
    # Avoid downloading any codec weights or relying on a random bout length.
    def decoder(manifest, device, decoder_state):
        assert device == "cpu" and decoder_state == "finetuned"
        assert manifest["regions"] == list(Regions.names)
        assert manifest["channels"] == microphones().names

    def audio(self, species, **kwargs):
        assert species == SPECIES
        assert kwargs == dict(channel="channel-002", region=place, call_type=call,
                              seed=625, temperature=1.1, max_frames=460)
        prefix = self._prefix(species, kwargs["call_type"], kwargs["channel"], kwargs["region"])
        assert len(prefix.written) == 3 + bool(call) and prefix.stated_len == 5 + bool(call)
        assert prefix.written[-1] == self.vocabulary.region_token(place)
        if call:
            assert prefix.written[1] == self.vocabulary.calltype_token(call)
        return np.ones(320, dtype=np.float32)

    monkeypatch.setattr("crowgpt.sample.codec_from_manifest", decoder)
    monkeypatch.setattr(Sampler, "audio", audio)
    out = tmp_path / "clips"
    main(["sample", "--checkpoint", str(model / "model.pt"), "--out", str(out),
          "--channel", "channel-002", "--region", place, "--seed", "625",
          *(["--call-type", call] if call else []),
          "--decoder-state", "finetuned", "--temperature", "1.1", "--max-frames", "460",
          "-n", "1"])
    assert [p.name for p in out.glob("*.wav")] == ["american-crow-00.wav"]
    entry, = json.loads((out / "samples.json").read_text())
    assert (entry["region"], entry["channel"], entry["seed"]) == (place, "channel-002", 625)
    assert entry.get("call_type") == call
    assert ("call_type" in entry) == bool(call)


def test_a_distinct_channel_fallback_gets_its_own_token(tmp_path):
    buckets = microphones()
    assert len(buckets.names) == 3
    buckets.fallback = "channel-unknown"
    loaded = ChannelBuckets.load(buckets.save(tmp_path / "channels.json"))
    assert loaded.names == [*microphones().names, "channel-unknown"]
    assert loaded.assign("missing") == loaded.names[-1]


@pytest.mark.parametrize("calls,units,with_channel,with_region", list(itertools.product(
    [(), ("caw", UNKNOWN)], [0, N_UNIT_BUCKETS], [False, True], [False, True])))
def test_all_prefix_combinations(tmp_path, calls, units, with_channel, with_region):
    original = token_files(tmp_path, calls, units)
    disk = TokenDataset(tmp_path, "train")
    before = disk.stream.copy()
    channels = microphones() if with_channel else None
    places = Regions({"a": "Interior West"}) if with_region else None
    vocab = Vocabulary(2, original.species, calls, channels.names if channels else (),
                       units, regions=places.names if places else ())
    assert vocab.duration_base == original.duration_base
    assert vocab.sampled_slots == 1 + bool(units)
    batcher = Batcher(disk, 2, 64, "cpu", vocabulary=vocab, channels=channels, regions=places)
    mask = LegalMask(vocab, 64).mask
    sampler = Sampler.__new__(Sampler)
    sampler.vocabulary = vocab
    for i, slug in enumerate(vocab.species):
        named = "Interior West" if i == 0 and with_region else None
        prefix = sampler._prefix(slug, calls[i] if calls else None, "channel-002", named)
        expected = [vocab.species_token(slug)]
        if calls:
            expected.append(vocab.calltype_token(calls[i]))
        if with_channel:
            expected.append(vocab.channel_token("channel-002"))
        if with_region:
            expected.append(vocab.region_token(named or UNKNOWN))
        assert prefix.written == expected
        if units:
            expected.append(vocab.unit_token(3))
        expected.append(vocab.duration_token(1.0))
        sequence = batcher.sequence(i)
        assert prefix.stated_len == vocab.prefix_len == len(expected)
        assert sequence[:vocab.prefix_len].tolist() == expected
        assert np.array_equal(sequence[vocab.prefix_len:], disk.sequence(i)[original.prefix_len:])
        for pos, tok in enumerate(sequence):
            assert mask[pos, tok]
        for pos, (a, b) in enumerate(vocab.prefix_slots()):
            assert mask[pos].nonzero().flatten().tolist() == list(range(a, b))
    assert np.array_equal(before, disk.stream)
    with pytest.raises(ValueError, match="unknown call type" if calls else "no call type"):
        sampler._prefix(SPECIES, call_type="unsupported")
    short = Batcher(disk, 1, len(batcher.sequence(0)) - 1, "cpu",
                    vocabulary=vocab, channels=channels, regions=places)
    assert short.usable == [0]
    with pytest.raises(ValueError):
        sampler._prefix(SPECIES, region="Utah")
    with pytest.raises(ValueError):
        sampler._prefix("rook", region="California")
    if with_region:
        assert sampler._prefix(SPECIES).written[-1] == vocab.region_token(UNKNOWN)
    else:
        with pytest.raises(ValueError, match="no region"):
            sampler._prefix(SPECIES, region="California")


def test_checkpoint_has_splices_but_shared_files_do_not(tmp_path, monkeypatch):
    monkeypatch.setenv("CROWGPT_ALLOW_CPU", "1")
    monkeypatch.setattr("crowgpt.sample.codec_from_manifest", lambda *a, **k: None)
    token_files(tmp_path, ("caw", UNKNOWN), N_UNIT_BUCKETS)
    old = {p: p.read_bytes() for p in tmp_path.iterdir()}
    trainer = Trainer(tmp_path, tmp_path, n_layer=1, n_head=2, n_embd=16, batch_size=2,
                      steps=1, eval_batches=1, channels=microphones(),
                      regions=Regions({"a": "Interior West"}), sliced_loss=True)
    for batcher in (trainer.train_batcher, trainer.eval_train_batcher, trainer.val_batcher):
        assert batcher.sequence(0)[3] == trainer.vocabulary.region_token("Interior West")
        assert torch.isfinite(trainer._loss(*batcher.batch()))
    trainer.run()
    assert all(p.read_bytes() == content for p, content in old.items())
    sampler = Sampler(tmp_path / "model.pt", device="cpu")
    assert sampler.manifest["regions"] == list(Regions.names)
    assert sampler.manifest["prefix_len"] == sampler.config.prefix_len == 6
    assert sampler.manifest["vocab_size"] == sampler.vocabulary.size == sampler.config.vocab_size
    args = dict(channel="channel-002", seed=1, max_frames=3)
    single = sampler.tokens(SPECIES, region="Interior West", **args)
    batch = sampler.batch_tokens([SPECIES, SPECIES], region=["Interior West", UNKNOWN], **args)
    for flat in (single, *batch):
        assert len(flat) % 2 == 0
        assert (flat // 1024 == np.arange(len(flat)) % 2).all()

    cached = sampler.batch_tokens([SPECIES, SPECIES], region=["Interior West", UNKNOWN],
                                  use_cache=True, **args)
    assert all(np.array_equal(a, b) for a, b in zip(batch, cached))
    paired = sampler.batch_tokens([SPECIES], region="Interior West", use_cache=True, **args)
    assert np.array_equal(paired[0], single)
