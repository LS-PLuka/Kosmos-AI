# Audio and TTS Validation

These checks are explicit physical diagnostics for Stage 02.1. Automated tests never open an audio
device. Review the selected device before enabling capture; installation of the `voice` extra is not
consent to use a microphone.

Stage 02.2 TTS automated tests use a simulated Piper process. Follow the independent installation,
configuration, hash, provenance, and licensing review in the
[Text-to-Speech specification](../architecture/text-to-speech.md) before real synthesis.

Stage 02.3 STT automated tests use fake models and synthetic PCM. Follow the manual model
installation, pinned revision, hash, offline, and privacy procedure in the
[Speech-to-Text specification](../architecture/speech-to-text.md) before real recognition.

Stage 02.4 VAD automated tests use fake ONNX sessions, synthetic PCM, and predefined
probabilities. Follow the pinned model, checksum, offline, threshold, and privacy procedure in the
[Voice Activity Detection specification](../architecture/voice-activity-detection.md) before real
detection. Automated simulation does not validate Silero behavior.

Stage 02.5 wake-word automated tests use fake ONNX sessions, synthetic PCM, and controlled scores.
Follow the three-artifact provenance, checksum, offline, threshold, and privacy procedure in the
[Wake Word Detection specification](../architecture/wake-word-detection.md) before real detection.
No trained Kosmos classifier is currently available.

Stage 02.8 adds a side-effect-free benchmark catalog and deterministic objective metrics. See the
[voice benchmark guide](voice-benchmark.md), [model comparison protocol](voice-model-evaluation.md),
and [physical checklist](voice-validation-checklist.md). A simulated PASS validates benchmark
software only and is not evidence for hardware, a real model, acoustic quality, or offline use.

## Install and inspect

```bash
uv sync --frozen --dev --extra voice
uv run --no-sync kosmos-audio --help
uv run --no-sync kosmos-audio devices
uv run --no-sync kosmos-audio status
uv sync --frozen --dev --extra vad
uv run --no-sync kosmos-vad status
uv sync --frozen --dev --extra wakeword
uv run --no-sync kosmos-wakeword status
```

`devices` and `status` enumerate metadata but do not open input or output streams. Device indices
are local to the current PortAudio enumeration and can change after a restart or hardware change.

On Windows, the SoundDevice wheel supplies PortAudio. On Ubuntu, install the distribution's runtime
PortAudio package manually if it is absent (commonly `libportaudio2`), then repeat `status`. Kosmos
does not execute administrative package installation.

## Windows CMD capture and playback

```bat
set KOSMOS_VOICE_ENABLED=true
uv run --no-sync kosmos-audio test-input --duration 3
uv run --no-sync kosmos-audio test-input --device 1 --duration 3 --playback
uv run --no-sync kosmos-audio test-output --device 3
set KOSMOS_VOICE_ENABLED=
```

## Ubuntu capture and playback

```bash
KOSMOS_VOICE_ENABLED=true uv run --no-sync kosmos-audio test-input --duration 3
KOSMOS_VOICE_ENABLED=true uv run --no-sync kosmos-audio test-input \
  --device 1 --duration 3 --playback
uv run --no-sync kosmos-audio test-output --device 3
```

Input defaults to mono signed 16-bit PCM at 16 kHz. `test-output` generates a 250 ms, 440 Hz mono
tone at 48 kHz and conservative amplitude unless `--sample-rate` is explicitly supplied. Playback
after capture occurs only after the microphone stream closes and retains PCM in memory only.

## Expected simulated examples

The following examples illustrate output shape only; they come from fake devices and are not proof
of physical compatibility:

```text
[0] Fake Microphone | input | host=Fake Host | in=2 | out=0 | default-rate=48000 Hz; default input
Voice enabled: no
Starting explicit microphone capture for 3 seconds; audio will remain in memory only.
Capture complete: 48000 frames, 96000 bytes, 3.000 seconds.
Playback complete.
Error: Audio device 9 was not found
Error: Voice support is not installed; install the 'voice' extra
Error: Input device does not support the requested PCM format
```

## Manual acceptance record

Record operating system, Python and SoundDevice versions, host API, selected devices, requested
formats, success or failure, and any overflow, underflow, permission, disconnect, or latency
observation. Do not commit recordings, device-private information, or raw PCM. Windows and Ubuntu
physical validation remain pending until the maintainer performs and records these checks.

For TTS, first run `kosmos-tts status` and `kosmos-tts voices`. Then run `synthesize` without
playback and record Piper version, model repository revision, locally calculated hashes, sample
rate, process duration, audio duration, bytes, frames, and real-time factor. Only then run `speak`
with a reviewed output device. Record pronunciation and voice-quality findings separately. Do not
commit generated audio, model weights, local paths, or raw diagnostic output containing private
device data. Real Windows and Ubuntu synthesis, physical playback, and Razo voice-quality
validation remain pending.

For STT, run `kosmos-stt status` and `kosmos-stt models` before enabling recognition. First use an
explicit reviewed WAV with `kosmos-stt transcribe --file sample.wav`; only then enable voice capture
and use `kosmos-stt listen --duration 5`. Record package and model revisions, local hashes,
language, threads, durations, RTF, segment observations, false transcriptions, and errors. Do not
commit recordings, transcripts, model files, device-private information, or local paths. Real
recognition, physical microphone, offline, performance, and model-selection validation remain
pending on Windows and Ubuntu.

For VAD, verify the pinned Silero revision, exact SHA-256, byte size, and local path before setting
`KOSMOS_VAD_ENABLED=true`. First run `kosmos-vad analyze --file sample.wav` with an explicit
reviewed compatible WAV. Only after offline file behavior is recorded should a maintainer set
`KOSMOS_VOICE_ENABLED=true` and run `kosmos-vad listen --duration 5`. Evaluate onset and offset
clipping, short words, natural pauses, silence, environmental and keyboard noise, background
speech, playback, maximum-duration splitting, RTF, CPU, and memory. Do not commit recordings,
probabilities, utterances, model files, device-private information, or local paths. Real Silero,
physical microphone, offline, performance, threshold, Brazilian Portuguese, Windows, and Ubuntu
validation remain pending.

For wake word, first record independently reviewed melspectrogram, embedding, and genuinely trained
Kosmos classifier artifacts, including immutable sources, licenses, sizes, and locally calculated
hashes. Run `kosmos-wakeword status`, `models`, and an explicit reviewed WAV before considering a
bounded `listen` command. Evaluate Brazilian Portuguese pronunciation, speech rate, distance,
silence, conversations, television, music, keyboard and environmental noise, near-sounding words,
repeated calls, continuous high scores, cooldown/rearm behavior, and assistant self-triggering.
Record false acceptances, false rejections, timing, RTF, CPU, and memory without committing audio,
scores, transcripts, model files, device-private information, or local paths. Real wake-word,
physical microphone, offline, performance, threshold, licensing, Windows, and Ubuntu validation
remain pending.

For the integrated bounded pipeline, source an explicit local environment file and run
`kosmos-voice status` before `kosmos-voice interact --duration 5 --no-playback`. Only after capture,
VAD, STT, Core, and synthesis results are reviewed should playback be enabled. On Ubuntu, optionally
compare `KOSMOS_TTS_OUTPUT_CHANNELS=1` and `2` on the explicitly selected device. Record state and
operation durations, but do not record raw PCM, transcripts, local paths, or private device names.
The existing Ubuntu evidence validates capture/playback and Piper/Razo separately; it does not yet
validate the complete physical pipeline, Faster Whisper, Silero, or wake-word inference.

## Real-time interaction validation

First leave `KOSMOS_VOICE_REALTIME_ENABLED=false` and confirm `kosmos-voice status` opens no device.
Then explicitly enable it and validate manual mode without playback:

```bash
export KOSMOS_VOICE_REALTIME_ENABLED=true
export KOSMOS_VOICE_REALTIME_ACTIVATION=manual
uv run --no-sync kosmos-voice realtime --activation manual --no-playback --metrics
```

On Windows PowerShell use `$env:KOSMOS_VOICE_REALTIME_ENABLED = "true"` and the same command. Review
automatic onset and endpoint behavior, silence timeout, Ctrl+C cleanup, discontinuities, and Core
context before enabling playback. Then evaluate half-duplex capture gating, post-playback recovery,
self-transcription, follow-up expiration, and the provisional `KOSMOS_TTS_LENGTH_SCALE=1.25` against
the explicit alternatives `1.00`, `1.05`, `1.10`, and `1.15` against the current `1.25` baseline.
Keep volume at neutral `1.0` during
cadence comparison unless attenuation is independently required.

Wake-word real-time validation must wait for a genuinely trained and reviewed Kosmos classifier.
Do not treat a fake detector as physical evidence or enable acoustic barge-in. Record actual
operation metrics, CPU, memory, routing, command clipping, false activation, assistant self-trigger,
and subjective cadence without saving raw PCM or private transcripts. Repeat on the primary Ubuntu
host in offline mode. These procedures are pending maintainer actions, not completed validation.
