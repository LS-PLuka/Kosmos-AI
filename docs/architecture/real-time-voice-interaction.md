# Real-Time Voice Interaction

Stage 02.7 adds an explicitly enabled, local real-time session above the Stage 02.1–02.6 voice
components. Automated tests establish deterministic architecture and simulated behavior only.
Physical integrated capture, real Silero and Faster Whisper inference, acoustic behavior, latency,
offline operation, and Ubuntu validation remain pending.

## Boundary and dependency direction

`RealTimeVoiceSession` owns the lifetime of one microphone stream and serializes endpointed
utterances through the existing `VoiceOrchestrator`. It does not create another Core Engine,
conversation store, STT, TTS, VAD, or playback stack. The caller creates one Core conversation
session and preserves its identifier for every interaction in the voice session.

```text
explicit session enablement
    -> one continuous capture stream
    -> discontinuity-aware distribution
       -> 512-frame VAD windows -> segmentation -> endpointed utterance
       -> 1280-frame wake-word windows -> activation policy
    -> existing STT -> Core -> TTS -> output policy -> playback
    -> bounded follow-up or activation standby
```

The bounded `kosmos-voice interact` path remains supported. An endpointed `Utterance` can now be
provided in `VoiceInteractionRequest`; in that case Stage 02.6 skips its bounded recapture and VAD
pass but preserves STT, Core transaction, TTS, playback, cancellation, authorization, and result
semantics.

## Continuous capture and ownership

`ContinuousAudioCapture` exposes explicit `start`, incremental `read`, `stop`, and `close`
operations. `SoundDeviceContinuousCapture` opens PortAudio only after an explicit real-time command.
It uses bounded native reads rather than a callback or an unbounded background queue. Each read
delivers exactly one configured block as `CapturedAudioChunk`, with a start frame and an explicit
discontinuity flag.

Only one stream owns the selected input device. Concurrent starts are rejected. Help, status,
imports, and configuration loading do not open a device. Stop and close are idempotent where no
stream is active. Device failures are translated at the adapter boundary; no different device is
selected silently.

Native input overflow is reported as discontinuity instead of joining samples across an unknown
gap. The real-time session resets framers, VAD recurrence, segmentation, wake-word inference, and
activation state before accepting later audio. Raw PCM is never logged or persisted.

## Framing and bounded memory

`RealTimeAudioDistributor` sends each ordered input block to the existing `AudioFramer` and
`WakeWordFramer`. It preserves arbitrary partial blocks independently until complete 512-sample VAD
or 1280-sample wake-word windows exist. Sample order is preserved and no second microphone stream
is opened. Residual memory is bounded below one window per consumer; there is no audio work queue.

The distributor validates the capture timeline. A backend overflow, explicit discontinuity, or
unexpected frame offset resets both consumers. Samples on opposite sides of a gap are never
presented as continuous inference input. The queue high-water metric is therefore the observed
combined residual frame count, not an invented callback queue depth.

## Activation and wake-word handoff

Manual activation is available without a classifier. Invoking `kosmos-voice realtime --activation
manual` is the explicit activation action, and the separate `KOSMOS_VOICE_REALTIME_ENABLED=true`
gate must also be present.

Wake-word mode requires all configured local artifacts and a ready detector. Missing or disabled
artifacts fail explicitly; there is no fallback to manual mode. During standby, the session retains
a bounded VAD-window pre-roll while evaluating wake-word windows. A confirmed detection activates
segmentation and immediately hands the retained windows to it, preserving speech that follows the
detection without requiring an artificial pause.

The current classifier contract identifies only the end of a scored 80 ms window, not exact spoken
word boundaries. Kosmos therefore retains up to `KOSMOS_VOICE_WAKE_WORD_HANDOFF_SECONDS` and does
not remove arbitrary words from the transcription. The wake phrase may remain in a transcript.
Stage 02.8 must evaluate that deterministic policy with the future trained classifier. Wake-word
recognition is activation, not authentication or authorization.

## Endpoint detection and follow-up

The existing deterministic segmenter owns speech onset, minimum speech, silence, pre-roll,
post-roll, short-utterance rejection, and maximum utterance duration. The real-time session feeds
it incrementally and submits only completed `Utterance` objects. Silence never creates a Core turn.
An initial speech timeout prevents an infinite activated wait.

Follow-up is disabled by default. When enabled, playback completion opens a bounded follow-up
window using the same Core conversation identifier. Speech creates another serialized interaction;
expiration returns wake-word sessions to activation standby and ends a manual CLI session. Follow-up
does not add tools, authorization, or permissions.

## State and transaction semantics

`RealTimeSessionState` exposes disabled, waiting-for-activation, listening, capturing-speech,
processing, follow-up, interrupting, cancelled, error, and closed states. An explicit transition
table rejects impossible changes. One session and one `VoiceOrchestrator` each reject conflicting
ownership, so Core turns cannot overlap.

Core remains the conversation transaction owner. Once Core commits a response, later synthesis,
playback, or interruption does not roll the turn back or generate it again. Results distinguish the
committed response from whether synthesis and playback completed. Partial LLM streaming and
incremental TTS are not implemented: current tool-aware Core orchestration commits complete
responses, and Piper returns one completed PCM result. The correct complete-response path is kept
instead of speaking hidden reasoning, tool payloads, or unstable partial output.

## Interruption, duplex policy, and self-transcription

Manual interruption delegates to `VoiceOrchestrator.cancel`. During playback it calls the playback
adapter's abort operation, prevents the interrupted buffer from being treated as completed, and
does not retry the Core turn. Cancellation remains cooperative during native STT and other worker
operations: cancelling an asyncio waiter does not terminate a native thread, and ownership is not
released until the worker returns. Piper cancellation kills and awaits its owned process.

The default and only automatically validated architecture is half-duplex. Continuous capture is
stopped before STT/Core/TTS/playback and restarted only after processing. A configurable recovery
interval discards newly captured frames after playback, then resets stateful processors. This is
capture gating, not acoustic echo cancellation. It prevents controlled fake assistant audio from
becoming an ordinary user turn, but physical speaker leakage still requires validation.

`KOSMOS_VOICE_ACOUSTIC_BARGE_IN_ENABLED` exists as an explicit experimental gate and defaults to
false. Enabling it currently returns a clear configuration error. Reliable acoustic barge-in needs
echo-cancellation and hardware evidence that do not exist in this stage. Explicit manual playback
interruption is implemented; recognition of a simultaneous acoustic interruption is not.

## Speech cadence and output policy

The durable vocal direction is a native Brazilian Portuguese masculine voice, apparent age 28–35,
moderately deep timbre, clear diction, calm confidence, controlled rhythm, and natural pauses.
JARVIS and Vision are tonal references only; Kosmos must not imitate a performer.

`KOSMOS_TTS_LENGTH_SCALE` is the current backend-native rate mechanism and now defaults to the
provisional value `1.25`. Piper interprets a higher scale as longer phoneme duration. The value is
passed once in `SpeechSynthesisSettings`; the orchestrator does not apply signal-level time
stretching, change pitch, or apply speed twice. This default is not acoustically approved.

`KOSMOS_TTS_VOLUME` remains an independent backend-neutral PCM output gain and now defaults to the
neutral value `1.0`. Existing explicit values such as `0.50` continue to attenuate playback.
`KOSMOS_TTS_SYNTHESIS_VOLUME` remains the Piper-native synthesis volume and defaults to `1.0`.
Kosmos changes neither operating-system master volume nor microphone gain.

Piper receives complete prepared text and existing bounded segmentation inserts line boundaries
between stable text segments. No artificial ellipses, per-word delays, semantic prosody claims, or
unverified emotional controls are added. Razo remains functional but provisional: its Brazilian
Portuguese naturalness, accent, cadence, and final suitability are not approved.

## Configuration

Configuration is loaded only from the explicit process environment.

| Variable | Default | Purpose |
| --- | --- | --- |
| `KOSMOS_VOICE_REALTIME_ENABLED` | `false` | Independent consent gate for continuous sessions |
| `KOSMOS_VOICE_REALTIME_ACTIVATION` | `manual` | `manual` or `wake-word` activation |
| `KOSMOS_VOICE_INITIAL_SPEECH_TIMEOUT_SECONDS` | `10` | Bounded wait after activation |
| `KOSMOS_VOICE_FOLLOW_UP_ENABLED` | `false` | Allow a bounded activation-free follow-up |
| `KOSMOS_VOICE_FOLLOW_UP_TIMEOUT_SECONDS` | `5` | Follow-up silence limit |
| `KOSMOS_VOICE_WAKE_WORD_HANDOFF_SECONDS` | `0.5` | Bounded retained activation audio |
| `KOSMOS_VOICE_POST_PLAYBACK_RECOVERY_SECONDS` | `0.25` | Half-duplex recovery discard window |
| `KOSMOS_VOICE_ACOUSTIC_BARGE_IN_ENABLED` | `false` | Reserved experimental gate; true is rejected |
| `KOSMOS_TTS_LENGTH_SCALE` | `1.25` | Provisional backend-native Piper cadence |
| `KOSMOS_TTS_VOLUME` | `1.0` | Backend-independent final PCM gain |

VAD maximum utterance, speech/silence thresholds, pre-roll, and post-roll remain owned by existing
VAD settings. Capture format, block size, and devices remain owned by Voice Foundation settings.

## CLI and lifecycle

```bash
kosmos-voice --help
kosmos-voice status
kosmos-voice realtime --activation manual --no-playback
kosmos-voice realtime --activation manual --follow-up --count 2 --metrics
kosmos-voice realtime --activation wake-word --metrics
```

`status` reports configuration and readiness without opening devices. `realtime` explicitly starts
the session. Ctrl+C follows the CLI's interruption path and the `finally` boundary closes capture,
playback, detector, recognizer, synthesizer, provider, and conversation resources. Terminal input is
not monitored concurrently in this stage, so manual interruption during an active CLI operation is
Ctrl+C; programmatic callers can use `interrupt()`.

## Metrics, privacy, and limits

Observed metrics include stream-open duration, captured frames and blocks, residual-buffer
high-water mark, exact recovery-discarded frames, residual VAD frames, discontinuity count,
unconfirmed speech candidates, and completed interaction count. Per-interaction diagnostics record
the VAD endpoint reason, speech/pre-roll/post-roll frames, fixed-boundary contact, STT segment count,
and the timestamp gap between the last STT segment and the detected speech end. A gap is a comparison
signal, not proof that Faster Whisper omitted words. Existing results retain actual VAD, STT, Core,
TTS, playback, and total durations. Kosmos does not call playback start
"first audible sound" and does not fabricate unsupported first-token or first-audio metrics.

All processing remains local and optional. No cloud service, paid API, automatic download,
persistent recording, transcript persistence, silent fallback, or automatic device selection was
added. Voice input remains ordinary untrusted user input and cannot bypass tool authorization or
execute development CLI syntax.

Known pending work includes physical continuous capture; real Faster Whisper, Silero, and trained
Kosmos wake-word inference; endpoint and threshold calibration; acoustic self-transcription and
barge-in testing; cadence and voice selection; Windows and Ubuntu physical testing; offline,
CPU/GPU, latency, memory, and licensing validation. These belong to maintainer validation and Stage
02.8, not to automated claims from this stage.
