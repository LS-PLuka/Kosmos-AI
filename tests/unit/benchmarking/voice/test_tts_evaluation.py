"""Controlled TTS model and cadence evaluation tests."""

import asyncio
import json
import struct
import sys
from pathlib import Path

import pytest

import kosmos.benchmarking.voice.tts_evaluation as tts_evaluation
import kosmos.voice.tts.config as tts_config
from kosmos.benchmarking.voice.tts_evaluation import (
    TTS_EVALUATION_SCALES,
    load_tts_evaluation_corpus,
    load_tts_evaluation_manifest,
    run_tts_evaluation,
    validate_tts_evaluation_artifacts,
)
from kosmos.voice.audio.models import AudioChunk, AudioFormat
from kosmos.voice.tts.config import TTSSettings, sha256_file
from kosmos.voice.tts.models import (
    SpeechSynthesisMetrics,
    SpeechSynthesisRequest,
    SpeechSynthesisResult,
)

_CANDIDATE_REVISION = "0ca208afc2a2ee102b1e961e72e0a7e4907be3d0"
_RAZO_REVISION = "9fd8930ed8da7a3edc086a0da8eec786d1ebce70"
_RAZO_SHA256 = "91c815ae67edd7fbdd37925e3639a6c3dc5f57e58034223caac2a5ec5ecf548f"


class FakeSynthesizer:
    def __init__(self, settings: TTSSettings, requests: list[SpeechSynthesisRequest]) -> None:
        self.settings = settings
        self.requests = requests

    @property
    def backend(self) -> str:
        return "piper"

    def is_available(self) -> bool:
        return True

    async def synthesize(self, request: SpeechSynthesisRequest) -> SpeechSynthesisResult:
        self.requests.append(request)
        audio = AudioChunk(struct.pack("<100h", *([100] * 100)), AudioFormat(10_000, 1))
        metrics = SpeechSynthesisMetrics(
            "piper",
            request.voice.identifier,
            len(request.text),
            0.005,
            audio.duration_seconds,
            audio.format.sample_rate,
            audio.frame_count,
            len(audio.data),
        )
        return SpeechSynthesisResult(audio, metrics)

    async def close(self) -> None:
        pass


def _manifest(tmp_path: Path) -> Path:
    voices = []
    for identifier in ("razo", "cadu", "faber", "jeff"):
        model = tmp_path / f"{identifier}.onnx"
        config = tmp_path / f"{identifier}.onnx.json"
        if identifier == "razo":
            model.write_bytes(b"model-razo")
        else:
            model.write_bytes(f"model-{identifier}".encode())
        config.write_text(
            json.dumps(
                {
                    "audio": {"sample_rate": 22_050},
                    "language": {"code": "pt_BR"},
                    "num_speakers": 1,
                    "espeak": {"voice": "pt-br"},
                    "phoneme_id_map": {"_": [0]},
                }
            ),
            encoding="utf-8",
        )
        voices.append(
            {
                "id": identifier,
                "model_path": model.name,
                "config_path": config.name,
                "model_sha256": _RAZO_SHA256 if identifier == "razo" else sha256_file(model),
                "config_sha256": sha256_file(config),
                "source_repository": (
                    "https://huggingface.co/Lucasllfs/Razo-piper-voice"
                    if identifier == "razo"
                    else "https://huggingface.co/rhasspy/piper-voices"
                ),
                "source_revision": _RAZO_REVISION if identifier == "razo" else _CANDIDATE_REVISION,
                "model_card_url": "https://example.invalid/MODEL_CARD",
            }
        )
    executable = Path(sys.executable)
    path = tmp_path / "manifest.json"
    path.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "engine": {
                    "executable": str(executable),
                    "sha256": sha256_file(executable),
                    "version": "1.8.0",
                },
                "voices": voices,
            }
        ),
        encoding="utf-8",
    )
    return path


def _trust_test_razo(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    original = sha256_file

    def test_hash(path: Path) -> str:
        if path == tmp_path / "razo.onnx":
            return _RAZO_SHA256
        return original(path)

    monkeypatch.setattr(tts_evaluation, "sha256_file", test_hash)
    monkeypatch.setattr(tts_config, "sha256_file", test_hash)


def test_corpus_covers_required_categories_and_cadence_matrix() -> None:
    corpus = load_tts_evaluation_corpus()

    assert {item.category for item in corpus.items} == {
        "conversation",
        "technical_terminology",
        "numbers",
        "punctuation",
        "humor",
        "long_sentence",
    }
    assert TTS_EVALUATION_SCALES == (1.0, 1.05, 1.1, 1.15, 1.25)


def test_manifest_requires_exact_candidate_order_and_full_revisions(tmp_path: Path) -> None:
    path = _manifest(tmp_path)
    document = json.loads(path.read_text(encoding="utf-8"))
    document["voices"][0]["source_revision"] = "main"
    path.write_text(json.dumps(document), encoding="utf-8")

    with pytest.raises(ValueError, match="full commit hash"):
        load_tts_evaluation_manifest(path)


def test_artifact_validation_rejects_changed_model(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    manifest = load_tts_evaluation_manifest(_manifest(tmp_path))
    _trust_test_razo(monkeypatch, tmp_path)
    manifest.voices[2].model_path.write_bytes(b"changed")

    with pytest.raises(ValueError, match="faber model SHA-256"):
        validate_tts_evaluation_artifacts(manifest)


def test_artifact_validation_requires_adjacent_piper_config(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    manifest = load_tts_evaluation_manifest(_manifest(tmp_path))
    _trust_test_razo(monkeypatch, tmp_path)
    voice = manifest.voices[1]
    alternate = tmp_path / "alternate.json"
    alternate.write_bytes(voice.config_path.read_bytes())
    document = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))
    document["voices"][1]["config_path"] = alternate.name
    document["voices"][1]["config_sha256"] = sha256_file(alternate)
    (tmp_path / "manifest.json").write_text(json.dumps(document), encoding="utf-8")

    with pytest.raises(ValueError, match=r"adjacent MODEL\.onnx\.json"):
        validate_tts_evaluation_artifacts(load_tts_evaluation_manifest(tmp_path / "manifest.json"))


def test_evaluation_exports_complete_matrix_without_subjective_scores(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    manifest = load_tts_evaluation_manifest(_manifest(tmp_path))
    _trust_test_razo(monkeypatch, tmp_path)
    requests: list[SpeechSynthesisRequest] = []

    def factory(settings: TTSSettings) -> FakeSynthesizer:
        return FakeSynthesizer(settings, requests)

    output = tmp_path / "results"
    report_path, scorecard_path = asyncio.run(
        run_tts_evaluation(manifest, output, synthesizer_factory=factory)
    )
    report = json.loads(report_path.read_text(encoding="utf-8"))
    expected_count = 4 * len(TTS_EVALUATION_SCALES) * len(load_tts_evaluation_corpus().items)

    assert len(requests) == expected_count
    assert len(report["measurements"]) == expected_count
    assert report["subjective_quality"] == "pending_maintainer_review"
    assert report["length_scales"] == [1.0, 1.05, 1.1, 1.15, 1.25]
    assert len(tuple((output / "audio").glob("*.wav"))) == expected_count
    scorecard = scorecard_path.read_text(encoding="utf-8")
    assert "naturalness_1_to_5" in scorecard
    assert ",,,,,,," in scorecard


def test_evaluation_refuses_to_overwrite_output_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    manifest = load_tts_evaluation_manifest(_manifest(tmp_path))
    _trust_test_razo(monkeypatch, tmp_path)
    output = tmp_path / "existing"
    output.mkdir()

    with pytest.raises(FileExistsError):
        asyncio.run(run_tts_evaluation(manifest, output))
