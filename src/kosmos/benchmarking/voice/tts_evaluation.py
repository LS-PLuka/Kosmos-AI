"""Reproducible, explicitly authorized local TTS candidate evaluation."""

import csv
import hashlib
import json
import wave
from collections.abc import Callable, Mapping
from dataclasses import asdict, dataclass
from pathlib import Path

from kosmos.benchmarking.voice.metrics import analyze_pcm, approximate_words_per_minute
from kosmos.voice.audio.models import AudioChunk
from kosmos.voice.tts.adapters.piper import PiperExternalProcessSynthesizer
from kosmos.voice.tts.config import TTSSettings, sha256_file
from kosmos.voice.tts.models import (
    SpeechSynthesisRequest,
    SpeechSynthesisSettings,
    SpeechVoice,
)
from kosmos.voice.tts.ports import SpeechSynthesizer

TTS_EVALUATION_SCHEMA_VERSION = 1
TTS_EVALUATION_SCALES = (1.0, 1.05, 1.1, 1.15, 1.25)
TTS_EVALUATION_VOICES = ("razo", "cadu", "faber", "jeff")
_CORPUS_PATH = Path(__file__).with_name("tts_corpus.json")
_SynthesizerFactory = Callable[[TTSSettings], SpeechSynthesizer]
_PIPER_VOICES_REPOSITORY = "https://huggingface.co/rhasspy/piper-voices"
_PIPER_VOICES_REVISION = "0ca208afc2a2ee102b1e961e72e0a7e4907be3d0"
_EXPECTED_SOURCES = {
    "razo": (
        "https://huggingface.co/Lucasllfs/Razo-piper-voice",
        "9fd8930ed8da7a3edc086a0da8eec786d1ebce70",
    ),
    "cadu": (_PIPER_VOICES_REPOSITORY, _PIPER_VOICES_REVISION),
    "faber": (_PIPER_VOICES_REPOSITORY, _PIPER_VOICES_REVISION),
    "jeff": (_PIPER_VOICES_REPOSITORY, _PIPER_VOICES_REVISION),
}
_RAZO_MODEL_SHA256 = "91c815ae67edd7fbdd37925e3639a6c3dc5f57e58034223caac2a5ec5ecf548f"


@dataclass(frozen=True, slots=True)
class TTSEvaluationVoice:
    """One manually acquired voice and its immutable provenance."""

    identifier: str
    model_path: Path
    config_path: Path
    model_sha256: str
    config_sha256: str
    source_repository: str
    source_revision: str
    model_card_url: str


@dataclass(frozen=True, slots=True)
class TTSEvaluationManifest:
    """Local Piper runtime and the complete controlled candidate set."""

    engine_executable: Path
    engine_sha256: str
    engine_version: str
    voices: tuple[TTSEvaluationVoice, ...]


@dataclass(frozen=True, slots=True)
class TTSCorpusItem:
    identifier: str
    category: str
    text: str


@dataclass(frozen=True, slots=True)
class TTSEvaluationCorpus:
    corpus_id: str
    language: str
    items: tuple[TTSCorpusItem, ...]
    sha256: str


def load_tts_evaluation_manifest(path: Path) -> TTSEvaluationManifest:
    """Load a local manifest without downloading or starting any process."""

    document = _load_json_object(path)
    if document.get("schema_version") != TTS_EVALUATION_SCHEMA_VERSION:
        raise ValueError("TTS evaluation manifest has an unsupported schema version")
    engine = _mapping(document.get("engine"), "engine")
    voices_value = document.get("voices")
    if not isinstance(voices_value, list):
        raise ValueError("TTS evaluation voices must be a list")

    base = path.resolve().parent
    voices = tuple(_load_voice(_mapping(value, "voice"), base) for value in voices_value)
    identifiers = tuple(voice.identifier for voice in voices)
    if identifiers != TTS_EVALUATION_VOICES:
        raise ValueError(
            "TTS evaluation voices must be ordered exactly as razo, cadu, faber, and jeff"
        )
    for voice in voices:
        if (voice.source_repository, voice.source_revision) != _EXPECTED_SOURCES[voice.identifier]:
            raise ValueError(f"TTS evaluation {voice.identifier} source is not the pinned source")
    if voices[0].model_sha256 != _RAZO_MODEL_SHA256:
        raise ValueError("TTS evaluation Razo model does not match the published SHA-256")
    engine_version = _text(engine.get("version"), "engine version")
    if engine_version != "1.8.0":
        raise ValueError("TTS evaluation engine version must be 1.8.0")

    return TTSEvaluationManifest(
        _local_path(_text(engine.get("executable"), "engine executable"), base),
        _sha256(engine.get("sha256"), "engine SHA-256"),
        engine_version,
        voices,
    )


def load_tts_evaluation_corpus() -> TTSEvaluationCorpus:
    """Load the versioned equal-text corpus distributed with Kosmos."""

    payload = _CORPUS_PATH.read_bytes()
    document = json.loads(payload)
    if not isinstance(document, dict) or document.get("schema_version") != 1:
        raise ValueError("TTS evaluation corpus has an unsupported schema version")
    values = document.get("items")
    if not isinstance(values, list) or not values:
        raise ValueError("TTS evaluation corpus must contain items")
    items = tuple(
        TTSCorpusItem(
            _text(_mapping(value, "corpus item").get("id"), "corpus item id"),
            _text(_mapping(value, "corpus item").get("category"), "corpus item category"),
            _text(_mapping(value, "corpus item").get("text"), "corpus item text"),
        )
        for value in values
    )
    if len({item.identifier for item in items}) != len(items):
        raise ValueError("TTS evaluation corpus item identifiers must be unique")

    return TTSEvaluationCorpus(
        _text(document.get("corpus_id"), "corpus id"),
        _text(document.get("language"), "corpus language"),
        items,
        hashlib.sha256(payload).hexdigest(),
    )


def validate_tts_evaluation_artifacts(manifest: TTSEvaluationManifest) -> None:
    """Validate all local artifacts and metadata before creating evaluation output."""

    _verify_file(manifest.engine_executable, manifest.engine_sha256, "Piper executable")
    for voice in manifest.voices:
        _verify_file(voice.model_path, voice.model_sha256, f"{voice.identifier} model")
        _verify_file(voice.config_path, voice.config_sha256, f"{voice.identifier} config")
        expected_config = voice.model_path.with_suffix(voice.model_path.suffix + ".json")
        if voice.config_path.absolute() != expected_config.absolute():
            raise ValueError(f"{voice.identifier} config must be the adjacent MODEL.onnx.json")
        settings = _settings(manifest, voice, TTS_EVALUATION_SCALES[0])
        metadata = settings.load_voice_metadata()
        language = metadata.language.replace("-", "_").casefold() if metadata.language else None
        if language != "pt_br" or metadata.speaker_count != 1:
            raise ValueError(f"{voice.identifier} must declare pt-BR and exactly one speaker")


async def run_tts_evaluation(
    manifest: TTSEvaluationManifest,
    output_directory: Path,
    *,
    synthesizer_factory: _SynthesizerFactory = PiperExternalProcessSynthesizer,
) -> tuple[Path, Path]:
    """Synthesize the fixed matrix without playback and export objective evidence."""

    validate_tts_evaluation_artifacts(manifest)
    corpus = load_tts_evaluation_corpus()
    output_directory.mkdir(parents=True, exist_ok=False)
    audio_directory = output_directory / "audio"
    audio_directory.mkdir()
    measurements: list[dict[str, object]] = []

    for voice in manifest.voices:
        for scale in TTS_EVALUATION_SCALES:
            settings = _settings(manifest, voice, scale)
            synthesizer = synthesizer_factory(settings)
            try:
                for item in corpus.items:
                    request = SpeechSynthesisRequest(
                        item.text,
                        SpeechVoice(voice.identifier, corpus.language),
                        SpeechSynthesisSettings(scale, 1.0),
                    )
                    result = await synthesizer.synthesize(request)
                    signal = analyze_pcm(result.audio)
                    relative_path = Path("audio") / (
                        f"{voice.identifier}__{scale:.2f}__{item.identifier}.wav"
                    )
                    _write_wav(output_directory / relative_path, result.audio)
                    measurements.append(
                        {
                            "voice": voice.identifier,
                            "length_scale": scale,
                            "corpus_item": item.identifier,
                            "category": item.category,
                            "audio_file": relative_path.as_posix(),
                            "process_duration_seconds": result.metrics.process_duration_seconds,
                            "audio_duration_seconds": result.metrics.audio_duration_seconds,
                            "real_time_factor": result.metrics.real_time_factor,
                            "approximate_words_per_minute": approximate_words_per_minute(
                                item.text, result.metrics.audio_duration_seconds
                            ),
                            "sample_rate": result.metrics.sample_rate,
                            "peak_amplitude": signal.peak_amplitude,
                            "clipped_samples": signal.clipped_samples,
                            "clipping_ratio": signal.clipping_ratio,
                        }
                    )
            finally:
                await synthesizer.close()

    report_path = output_directory / "evaluation.json"
    scorecard_path = output_directory / "scorecard.csv"
    _write_report(report_path, manifest, corpus, measurements)
    _write_scorecard(scorecard_path, measurements)
    return report_path, scorecard_path


def _load_voice(value: Mapping[str, object], base: Path) -> TTSEvaluationVoice:
    return TTSEvaluationVoice(
        _text(value.get("id"), "voice id"),
        _local_path(_text(value.get("model_path"), "model path"), base),
        _local_path(_text(value.get("config_path"), "config path"), base),
        _sha256(value.get("model_sha256"), "model SHA-256"),
        _sha256(value.get("config_sha256"), "config SHA-256"),
        _text(value.get("source_repository"), "source repository"),
        _revision(value.get("source_revision")),
        _text(value.get("model_card_url"), "model card URL"),
    )


def _settings(
    manifest: TTSEvaluationManifest, voice: TTSEvaluationVoice, scale: float
) -> TTSSettings:
    return TTSSettings(
        enabled=True,
        executable=manifest.engine_executable,
        model_path=voice.model_path,
        config_path=voice.config_path,
        voice_identifier=voice.identifier,
        length_scale=scale,
        volume=1.0,
        synthesis_volume=1.0,
        model_sha256=voice.model_sha256,
        config_sha256=voice.config_sha256,
    )


def _verify_file(path: Path, expected_sha256: str, label: str) -> None:
    if not path.is_file():
        raise ValueError(f"{label} is unavailable")
    if sha256_file(path) != expected_sha256:
        raise ValueError(f"{label} SHA-256 does not match")


def _write_wav(path: Path, audio: AudioChunk) -> None:
    with wave.open(str(path), "wb") as output:
        output.setnchannels(audio.format.channels)
        output.setsampwidth(audio.format.sample_format.sample_width)
        output.setframerate(audio.format.sample_rate)
        output.writeframes(audio.data)


def _write_report(
    path: Path,
    manifest: TTSEvaluationManifest,
    corpus: TTSEvaluationCorpus,
    measurements: list[dict[str, object]],
) -> None:
    document = {
        "schema_version": TTS_EVALUATION_SCHEMA_VERSION,
        "evidence": "objective_local_synthesis_only",
        "subjective_quality": "pending_maintainer_review",
        "engine": {
            "name": "piper",
            "version": manifest.engine_version,
            "sha256": manifest.engine_sha256,
        },
        "voices": [
            {
                "id": voice.identifier,
                "model_sha256": voice.model_sha256,
                "config_sha256": voice.config_sha256,
                "source_repository": voice.source_repository,
                "source_revision": voice.source_revision,
                "model_card_url": voice.model_card_url,
            }
            for voice in manifest.voices
        ],
        "corpus": {
            "id": corpus.corpus_id,
            "language": corpus.language,
            "sha256": corpus.sha256,
            "items": [asdict(item) for item in corpus.items],
        },
        "length_scales": list(TTS_EVALUATION_SCALES),
        "synthesis_volume": 1.0,
        "output_gain": 1.0,
        "measurements": measurements,
    }
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(document, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")


def _write_scorecard(path: Path, measurements: list[dict[str, object]]) -> None:
    subjective_fields = (
        "pt_br_authenticity_1_to_5",
        "pronunciation_1_to_5",
        "naturalness_1_to_5",
        "cadence_1_to_5",
        "pauses_1_to_5",
        "listening_comfort_1_to_5",
        "kosmos_fit_1_to_5",
        "notes",
    )
    objective_fields = ("voice", "length_scale", "corpus_item", "audio_file")
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=objective_fields + subjective_fields)
        writer.writeheader()
        for measurement in measurements:
            row = {name: measurement[name] for name in objective_fields}
            row.update(dict.fromkeys(subjective_fields, ""))
            writer.writerow(row)


def _load_json_object(path: Path) -> Mapping[str, object]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise ValueError("TTS evaluation manifest is not readable JSON") from error
    return _mapping(value, "manifest")


def _mapping(value: object, name: str) -> Mapping[str, object]:
    if not isinstance(value, dict) or not all(isinstance(key, str) for key in value):
        raise ValueError(f"TTS evaluation {name} must be an object")
    return value


def _text(value: object, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"TTS evaluation {name} must be non-empty text")
    return value.strip()


def _sha256(value: object, name: str) -> str:
    text = _text(value, name).lower()
    if len(text) != 64 or any(character not in "0123456789abcdef" for character in text):
        raise ValueError(f"TTS evaluation {name} must be lowercase hexadecimal")
    return text


def _revision(value: object) -> str:
    revision = _text(value, "source revision").lower()
    if len(revision) != 40 or any(character not in "0123456789abcdef" for character in revision):
        raise ValueError("TTS evaluation source revision must be a full commit hash")
    return revision


def _local_path(value: str, base: Path) -> Path:
    path = Path(value).expanduser()
    return path if path.is_absolute() else (base / path).resolve()
