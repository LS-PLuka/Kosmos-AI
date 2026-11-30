from array import array

import pytest

from kosmos.voice.audio import AudioChunk, AudioFormat
from kosmos.voice.exceptions import AudioConfigurationError
from kosmos.voice.tts.output import apply_output_gain, mono_to_stereo


def _samples(chunk: AudioChunk) -> list[int]:
    values = array("h")
    values.frombytes(chunk.data)
    return values.tolist()


def test_output_gain_attenuates_actual_pcm_and_preserves_format() -> None:
    source = array("h", [-32768, -3, 0, 3, 32767])
    chunk = AudioChunk(source.tobytes(), AudioFormat(22_050, 1))

    output = apply_output_gain(chunk, 0.5)

    assert _samples(output) == [-16384, -1, 0, 1, 16383]
    assert output.format == chunk.format


def test_output_gain_preserves_silence_and_never_amplifies() -> None:
    chunk = AudioChunk(array("h", [0, 0, 0]).tobytes(), AudioFormat(16_000, 1))

    assert apply_output_gain(chunk, 0.0).data == chunk.data
    assert apply_output_gain(chunk, 1.0) is chunk
    with pytest.raises(AudioConfigurationError):
        apply_output_gain(chunk, 1.01)


def test_mono_to_stereo_duplicates_each_sample_without_resampling() -> None:
    chunk = AudioChunk(array("h", [-32768, 0, 32767]).tobytes(), AudioFormat(22_050, 1))

    output = mono_to_stereo(chunk)

    assert _samples(output) == [-32768, -32768, 0, 0, 32767, 32767]
    assert output.format == AudioFormat(22_050, 2)
    assert output.frame_count == chunk.frame_count
