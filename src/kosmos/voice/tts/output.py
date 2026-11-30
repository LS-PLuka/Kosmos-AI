"""Backend-independent policies applied immediately before speech playback."""

import math
import sys
from array import array

from kosmos.voice.audio.models import AudioChunk, AudioFormat, SampleFormat
from kosmos.voice.exceptions import AudioConfigurationError


def apply_output_gain(chunk: AudioChunk, gain: float) -> AudioChunk:
    """Attenuate signed 16-bit PCM without changing its framing metadata."""

    if (
        isinstance(gain, bool)
        or not isinstance(gain, (int, float))
        or not math.isfinite(gain)
        or not 0.0 <= gain <= 1.0
    ):
        raise AudioConfigurationError("Speech output gain must be finite and from 0 to 1")
    if chunk.format.sample_format is not SampleFormat.SIGNED_16_LE:
        raise AudioConfigurationError("Speech output gain requires signed 16-bit PCM")
    if gain == 1.0 or not chunk.data:
        return chunk

    samples = array("h")
    samples.frombytes(chunk.data)
    if sys.byteorder != "little":
        samples.byteswap()
    for index, sample in enumerate(samples):
        samples[index] = int(sample * gain)
    if sys.byteorder != "little":
        samples.byteswap()

    return AudioChunk(samples.tobytes(), chunk.format)


def mono_to_stereo(chunk: AudioChunk) -> AudioChunk:
    """Duplicate each mono sample into an interleaved stereo frame when explicitly selected."""

    if chunk.format.channels != 1:
        raise AudioConfigurationError("Mono-to-stereo conversion requires mono PCM")
    if chunk.format.sample_format is not SampleFormat.SIGNED_16_LE:
        raise AudioConfigurationError("Mono-to-stereo conversion requires signed 16-bit PCM")

    stereo = bytearray(len(chunk.data) * 2)
    write_offset = 0
    for read_offset in range(0, len(chunk.data), 2):
        sample = chunk.data[read_offset : read_offset + 2]
        stereo[write_offset : write_offset + 2] = sample
        stereo[write_offset + 2 : write_offset + 4] = sample
        write_offset += 4

    audio_format = AudioFormat(chunk.format.sample_rate, 2, chunk.format.sample_format)
    return AudioChunk(bytes(stereo), audio_format)
