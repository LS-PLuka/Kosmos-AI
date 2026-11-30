"""Deterministic objective metrics for voice benchmark evidence."""

import math
import re
import statistics
import struct
import unicodedata
from dataclasses import dataclass
from string import punctuation

from kosmos.voice.audio.models import AudioChunk, SampleFormat


@dataclass(frozen=True, slots=True)
class ErrorRateMetrics:
    reference_units: int
    hypothesis_units: int
    substitutions: int
    deletions: int
    insertions: int
    error_rate: float


@dataclass(frozen=True, slots=True)
class TranscriptionEvaluation:
    raw_word: ErrorRateMetrics
    normalized_word: ErrorRateMetrics
    raw_character: ErrorRateMetrics
    normalized_character: ErrorRateMetrics
    normalized_reference: str
    normalized_hypothesis: str


@dataclass(frozen=True, slots=True)
class AudioSignalMetrics:
    frames: int
    duration_seconds: float
    peak_amplitude: int
    mean_absolute_amplitude: float
    root_mean_square: float
    silent: bool
    clipped_samples: int
    clipping_ratio: float


@dataclass(frozen=True, slots=True)
class WakeWordEvaluation:
    positives: int
    negatives: int
    true_positives: int
    false_positives: int
    false_negatives: int
    true_negatives: int
    false_rejection_rate: float | None
    false_acceptance_rate: float | None
    observation_hours: float
    false_accepts_per_hour: float | None


@dataclass(frozen=True, slots=True)
class DescriptiveStatistics:
    count: int
    minimum: float
    maximum: float
    mean: float
    median: float


def normalize_transcript(
    text: str,
    *,
    case_sensitive: bool = False,
    preserve_accents: bool = True,
) -> str:
    """Apply documented normalization without changing numbers or technical identifiers."""

    if not isinstance(text, str):
        raise TypeError("transcript must be text")
    value = unicodedata.normalize("NFC", text)
    if not preserve_accents:
        value = "".join(
            character
            for character in unicodedata.normalize("NFD", value)
            if unicodedata.category(character) != "Mn"
        )
    if not case_sensitive:
        value = value.casefold()
    extra_punctuation = "\u201c\u201d\u2018\u2019\u2026\u2014\u2013"
    removable = punctuation.replace("_", "") + extra_punctuation
    translation = str.maketrans({character: " " for character in removable})
    value = value.translate(translation)
    return " ".join(value.split())


def evaluate_transcription(reference: str, hypothesis: str) -> TranscriptionEvaluation:
    """Return raw and normalized WER/CER while preserving Portuguese accents."""

    normalized_reference = normalize_transcript(reference)
    normalized_hypothesis = normalize_transcript(hypothesis)
    return TranscriptionEvaluation(
        raw_word=_error_rate(reference.split(), hypothesis.split()),
        normalized_word=_error_rate(normalized_reference.split(), normalized_hypothesis.split()),
        raw_character=_error_rate(tuple(reference), tuple(hypothesis)),
        normalized_character=_error_rate(tuple(normalized_reference), tuple(normalized_hypothesis)),
        normalized_reference=normalized_reference,
        normalized_hypothesis=normalized_hypothesis,
    )


def analyze_pcm(audio: AudioChunk, *, silence_threshold: int = 32) -> AudioSignalMetrics:
    """Measure signed 16-bit PCM without retaining or reporting raw samples."""

    if audio.format.sample_format is not SampleFormat.SIGNED_16_LE:
        raise ValueError("audio analysis requires signed 16-bit little-endian PCM")
    if isinstance(silence_threshold, bool) or not 0 <= silence_threshold <= 32_767:
        raise ValueError("silence threshold must be from 0 to 32767")
    samples = tuple(value[0] for value in struct.iter_unpack("<h", audio.data))
    if not samples:
        return AudioSignalMetrics(0, 0.0, 0, 0.0, 0.0, True, 0, 0.0)
    absolute = tuple(abs(value) for value in samples)
    clipped = sum(value in {-32_768, 32_767} for value in samples)
    mean_absolute = sum(absolute) / len(absolute)
    rms = math.sqrt(sum(value * value for value in samples) / len(samples))
    return AudioSignalMetrics(
        audio.frame_count,
        audio.duration_seconds,
        max(absolute),
        mean_absolute,
        rms,
        max(absolute) <= silence_threshold,
        clipped,
        clipped / len(samples),
    )


def evaluate_wake_word(
    expected: tuple[bool, ...],
    detected: tuple[bool, ...],
    *,
    observation_seconds: float,
) -> WakeWordEvaluation:
    """Calculate rates with explicit denominators and observation duration."""

    if len(expected) != len(detected) or not expected:
        raise ValueError("wake-word datasets must be non-empty and equal in length")
    if not all(isinstance(value, bool) for value in expected + detected):
        raise TypeError("wake-word labels and decisions must be boolean")
    if (
        isinstance(observation_seconds, bool)
        or not isinstance(observation_seconds, int | float)
        or not math.isfinite(observation_seconds)
        or observation_seconds < 0
    ):
        raise ValueError("observation duration must be finite and non-negative")
    tp = sum(wanted and actual for wanted, actual in zip(expected, detected, strict=True))
    fp = sum(not wanted and actual for wanted, actual in zip(expected, detected, strict=True))
    fn = sum(wanted and not actual for wanted, actual in zip(expected, detected, strict=True))
    tn = len(expected) - tp - fp - fn
    positives = tp + fn
    negatives = fp + tn
    hours = observation_seconds / 3600
    return WakeWordEvaluation(
        positives,
        negatives,
        tp,
        fp,
        fn,
        tn,
        fn / positives if positives else None,
        fp / negatives if negatives else None,
        hours,
        fp / hours if hours else None,
    )


def descriptive_statistics(values: tuple[float, ...]) -> DescriptiveStatistics:
    """Summarize measured samples without unreliable small-sample percentiles."""

    if not values or any(not math.isfinite(value) for value in values):
        raise ValueError("statistics require finite measured values")
    return DescriptiveStatistics(
        len(values), min(values), max(values), statistics.fmean(values), statistics.median(values)
    )


def approximate_words_per_minute(text: str, audio_duration_seconds: float) -> float:
    """Return a text-based cadence aid, not an acoustic quality judgment."""

    if not math.isfinite(audio_duration_seconds) or audio_duration_seconds <= 0:
        raise ValueError("audio duration must be finite and positive")
    words = re.findall(r"\b[\wÀ-ÿ]+(?:[-'][\wÀ-ÿ]+)?\b", text, flags=re.UNICODE)
    return len(words) * 60 / audio_duration_seconds


def _error_rate(
    reference: tuple[str, ...] | list[str], hypothesis: tuple[str, ...] | list[str]
) -> ErrorRateMetrics:
    rows: list[list[tuple[int, int, int, int]]] = [
        [(index, 0, index, 0) for index in range(len(hypothesis) + 1)]
    ]
    for ref_index, ref_value in enumerate(reference, start=1):
        row = [(ref_index, 0, 0, ref_index)]
        for hyp_index, hyp_value in enumerate(hypothesis, start=1):
            if ref_value == hyp_value:
                row.append(rows[ref_index - 1][hyp_index - 1])
                continue
            substitution = rows[ref_index - 1][hyp_index - 1]
            deletion = rows[ref_index - 1][hyp_index]
            insertion = row[hyp_index - 1]
            choices = (
                (substitution[0] + 1, substitution[1] + 1, substitution[2], substitution[3]),
                (deletion[0] + 1, deletion[1], deletion[2], deletion[3] + 1),
                (insertion[0] + 1, insertion[1], insertion[2] + 1, insertion[3]),
            )
            row.append(min(choices))
        rows.append(row)
    distance, substitutions, insertions, deletions = rows[-1][-1]
    denominator = len(reference)
    rate = distance / denominator if denominator else (0.0 if not hypothesis else 1.0)
    return ErrorRateMetrics(
        denominator,
        len(hypothesis),
        substitutions,
        deletions,
        insertions,
        rate,
    )
