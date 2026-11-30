"""Objective voice metric regression tests."""

import struct

import pytest

from kosmos.benchmarking.voice.metrics import (
    analyze_pcm,
    approximate_words_per_minute,
    evaluate_transcription,
    evaluate_wake_word,
    normalize_transcript,
)
from kosmos.voice.audio import AudioChunk, AudioFormat


def test_transcription_reports_raw_and_normalized_word_and_character_errors() -> None:
    result = evaluate_transcription("Olá, PostgreSQL!", "olá PostgreSQL")

    assert result.raw_word.error_rate == 1.0
    assert result.normalized_word.error_rate == 0.0
    assert result.normalized_character.error_rate == 0.0
    assert result.normalized_reference == "olá postgresql"


def test_normalization_preserves_accents_numbers_and_technical_tokens() -> None:
    normalized = normalize_transcript("AÇÃO 21: API_v2")

    assert normalized == "ação 21 api_v2"
    assert normalize_transcript("ação", preserve_accents=False) == "acao"


@pytest.mark.parametrize(
    ("reference", "hypothesis", "substitutions", "deletions", "insertions"),
    [
        ("um dois", "um três", 1, 0, 0),
        ("um dois", "um", 0, 1, 0),
        ("um", "um dois", 0, 0, 1),
        ("", "extra", 0, 0, 1),
    ],
)
def test_word_error_rate_classifies_edit_operations(
    reference: str,
    hypothesis: str,
    substitutions: int,
    deletions: int,
    insertions: int,
) -> None:
    metrics = evaluate_transcription(reference, hypothesis).raw_word

    assert metrics.substitutions == substitutions
    assert metrics.deletions == deletions
    assert metrics.insertions == insertions


def test_pcm_analysis_measures_silence_amplitude_and_clipping() -> None:
    samples = (0, 16, -32, 32_767, -32_768)
    audio = AudioChunk(struct.pack("<5h", *samples), AudioFormat(16_000, 1))

    result = analyze_pcm(audio)

    assert result.frames == 5
    assert result.peak_amplitude == 32_768
    assert result.clipped_samples == 2
    assert result.clipping_ratio == pytest.approx(0.4)
    assert result.silent is False


def test_wake_word_rates_preserve_denominators_and_observation_duration() -> None:
    result = evaluate_wake_word(
        (True, True, False, False),
        (True, False, True, False),
        observation_seconds=7200,
    )

    assert result.positives == 2
    assert result.negatives == 2
    assert result.false_rejection_rate == pytest.approx(0.5)
    assert result.false_acceptance_rate == pytest.approx(0.5)
    assert result.false_accepts_per_hour == pytest.approx(0.5)


def test_text_based_speaking_rate_is_explicitly_approximate() -> None:
    assert approximate_words_per_minute("um dois três quatro", 2.0) == pytest.approx(120.0)
