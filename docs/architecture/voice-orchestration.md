# Voice Orchestration

Stage 02.6 coordinates the existing bounded voice components with the Stage 01 Core Engine and
remains the downstream pipeline used by Stage 02.7. Every interaction starts from an explicit manual
request or an already validated `WakeWordDetection` event, owns at most one pipeline instance, and
retains audio only in memory.

## Pipeline and lifecycle

```text
explicit activation -> capture -> VAD/segmentation -> STT -> Core Engine
                    -> text preparation -> TTS -> output gain -> optional stereo -> playback
```

`VoiceOrchestrator` depends on the existing `AudioCapture`, `VoiceActivityDetector`,
`SpeechSegmenter`, `SpeechRecognizer`, `CoreOrchestrator`, `SpeechSynthesizer`, and `AudioPlayback`
contracts. It does not reproduce their backend behavior. Observable states correspond to actual
operations: capturing, detecting speech, transcribing, thinking, synthesizing, and speaking. A
terminal result records completed, cancelled, or failed state before the orchestrator returns to
idle. A locked orchestrator rejects a conflicting interaction.

Capture is duration-bounded. The fixed 16 kHz mono PCM is losslessly framed for Silero and passed
through the existing segmenter, preserving pre-roll, post-roll, discontinuity checks, and maximum
utterance limits. Confirmed silence returns `no_speech`; it never reaches STT or Core. An empty or
`no_transcription` recognition result also ends before a conversation turn is created.

Metrics distinguish continuous silence from an unconfirmed speech candidate, record when confirmed
speech reaches the fixed capture boundary, expose the endpoint reason and retained roll frames, and
compare the last STT segment timestamp with the detected speech end. These scalar diagnostics retain
neither PCM nor transcript content and cannot by themselves establish a transcription omission.

## Activation and sessions

Manual activation is the implemented diagnostic path. Wake-word activation accepts only an
explicit validated event; absence of an event returns `activation_unavailable`. The wake word is
not authentication and changes no authorization. No trained Kosmos classifier exists, so the CLI
does not claim wake-word readiness.

Stage 02.6 by itself begins a separate bounded command capture. Stage 02.7 can instead supply an
already endpointed `Utterance`, skipping bounded recapture and its second VAD pass while preserving
all downstream transaction and cancellation semantics. The real-time session owns bounded
wake-word handoff.

The caller creates one Core session and reuses its identifier across interactions. Transcription
is passed to `CoreOrchestrator.generate` as ordinary user text. Development CLI syntax such as
`/exit` or `/tools` is not parsed. Tool selection and `ToolAuthorization` remain explicit caller
inputs; the diagnostic CLI advertises no tools and grants none.

## Transaction and failure boundaries

Recognition must succeed before Core receives a turn. Core owns conversation commit semantics. A
completed Core response may therefore already be committed when synthesis or playback fails. The
voice result retains the transcript, Core result, and response, reports `synthesis_failed` or
`playback_failed`, and never retries, regenerates, duplicates, or rolls back that turn.

Measured durations use monotonic clocks and exist only for operations actually started. Capture,
audio, VAD, recognition, Core, synthesis, playback, and total durations are distinct; nested
component metrics remain available in their original results. None is described as time to first
token or first audible output.

Cancellation is cooperative. The orchestrator checks cancellation between stages, requests
playback stop while speaking, and Piper kills and awaits its owned subprocess. Blocking capture and
playback calls cannot always stop immediately; ownership remains locked until their native call
actually returns. Cancelling an `asyncio.to_thread` waiter is not treated as native cancellation.
Faster Whisper may likewise finish native worker activity before its adapter becomes reusable.
Stage 02.7 adds programmatic manual interruption above this boundary. Acoustic barge-in and
validated full-duplex audio remain unavailable.

## Speech output policy

`KOSMOS_TTS_VOLUME` is the backend-independent linear PCM output gain and defaults to the neutral
value `1.0`. Existing explicit values such as `0.50` remain compatible attenuation settings. It is
applied exactly once, immediately before playback, after synthesis and before optional channel
conversion. Its valid range is 0 through 1, so it cannot amplify, clip, or overflow. Signed 16-bit
values are multiplied with truncation toward zero; silence, sample rate, frame count, and channel
layout are preserved. This is digital attenuation, not a guarantee of perceived loudness or sound
pressure.

`KOSMOS_TTS_SYNTHESIS_VOLUME` remains a separate Piper-specific synthesis control and defaults to
`1.0`. Rate remains independent through `KOSMOS_TTS_LENGTH_SCALE`, provisionally `1.25`. No operating
system master volume, microphone gain, or normalization is modified.

Mono is preserved by default. `KOSMOS_TTS_OUTPUT_CHANNELS=2` explicitly duplicates every mono
sample into left and right channels without resampling or amplitude changes. Conversion is never
automatic, device indices are never changed, and non-stereo devices are not assumed. The observed
Ubuntu left-channel behavior was resolved by changing the playback route, but its root cause is
not established; both the route and explicit conversion policy require physical validation.

## Piper 1.8 compatibility

Ubuntu validation showed that Piper 1.8.0 ignored the supplied `--config` in the tested path and
discovered `MODEL.onnx.json`. Kosmos now validates the configured JSON and requires
`KOSMOS_TTS_CONFIG_PATH` to name exactly that discovered sibling. It does not copy, rename, or
modify external files. The maintainer must create the expected local copy explicitly. The adapter
omits the ineffective argument, ensuring the file Kosmos validates is the file Piper loads.

Executable lookup deliberately preserves the virtual-environment launcher returned by `which`.
Resolving it to a base Python installation could escape the runtime that contains Piper. Automated
coverage now asserts the preserved launcher contract across platforms.

## Configuration and diagnostics

Configuration continues to come only from explicit environment variables. Kosmos performs no
`.env` discovery. For local development, copy
`docs/development/voice-environment.example.sh` outside the repository, insert local paths and
hashes, protect the file, and source it explicitly. Process environment values are the sole
precedence level.

After `uv sync --frozen --dev --extra voice --extra stt --extra vad`, use:

```bash
uv run --no-sync kosmos-voice --help
uv run --no-sync kosmos-voice status
uv run --no-sync kosmos-voice interact --duration 5 --no-playback
uv run --no-sync kosmos-voice interact --duration 5 --count 3
```

`help` and `status` never open audio devices. `interact` is the only integrated command and starts
each capture explicitly. `--count` reuses one in-memory Core session. Input and output devices are
selected through `KOSMOS_VOICE_INPUT_DEVICE` and `KOSMOS_VOICE_OUTPUT_DEVICE`.

Windows PowerShell uses the same entry points after setting environment values with
`$env:KOSMOS_... = "value"`:

```powershell
uv sync --frozen --dev --extra voice --extra stt --extra vad
uv run --no-sync kosmos-voice status
uv run --no-sync kosmos-voice interact --duration 5 --no-playback
uv run --no-sync kosmos-voice interact --duration 5 --count 3
```

## Validation status and boundaries

Automated tests use deterministic fakes: they prove coordination, state, PCM gain, channel
duplication, partial results, concurrency, and cleanup contracts, not physical audio or model
quality. Maintainer Ubuntu evidence confirms real 16 kHz mono capture/playback and Piper 1.8/Razo
synthesis on CPU. Razo remains operational but unapproved because pronunciation, naturalness, and
cadence are inadequate. Real Faster Whisper, Silero, wake-word inference, integrated physical
pipeline, offline behavior, thresholds, performance, stereo routing, and Windows physical audio
remain pending. Stage 02.7 automated architecture is implemented separately; its physical
validation and Stage 02.8 benchmark work remain pending.

Known Core findings remain outside this stage: Qwen tool selection for item counting is
inconsistent, and Portuguese grammatical gender and configured honorific usage are not fully
reliable. Voice orchestration does not redesign Core Intelligence.
