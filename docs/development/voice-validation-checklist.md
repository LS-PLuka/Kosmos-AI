# Stage 02 Physical Voice Validation Checklist

## Preparation on Ubuntu

Run only after reviewing local paths, licenses, checksums, and devices. Package installation and
model acquisition remain explicit maintainer actions.

```bash
git status --short
uv lock --check
uv sync --frozen --dev --extra voice --extra stt --extra vad --extra wakeword
cp docs/development/voice-environment.example.sh ../kosmos-voice-local.sh
chmod 600 ../kosmos-voice-local.sh
sha256sum /absolute/path/to/piper /absolute/path/to/*.onnx \
  /absolute/path/to/*.onnx.json
source ../kosmos-voice-local.sh
uv run --offline --no-sync kosmos-audio devices
uv run --offline --no-sync kosmos-audio status
uv run --offline --no-sync kosmos-tts status
uv run --offline --no-sync kosmos-stt status
uv run --offline --no-sync kosmos-vad status
uv run --offline --no-sync kosmos-wakeword status
uv run --offline --no-sync kosmos-voice status
uv run --offline --no-sync kosmos-voice-benchmark --list-scenarios
```

Do not proceed when an expected local artifact, immutable revision, model card, checksum, or device
selection is unknown. The custom Kosmos classifier does not yet exist and must remain disabled.

## Ordered validation

1. Capture three seconds without playback; confirm mono 16 kHz signed 16-bit PCM and stream close.
2. Play the diagnostic tone on the reviewed output. Test mono and explicit stereo duplication at
   comfortable system volume; confirm equal left/right samples without changing OS volume.
3. Synthesize the equal comparison corpus without playback for Razo, Cadu, Faber, and Jeff where
   independently approved and installed. Record exact revisions, hashes, process/audio durations,
   RTF, amplitude, and clipping. Then conduct the maintainer scorecard at Piper length scales
   `1.00`, `1.05`, `1.10`, `1.15`, and the current `1.25` baseline.
4. Transcribe the consented held-out corpus with Base and Small, separately. Record cold load, warm
   latency, RTF, WER/CER, empty rate, memory, CPU, and exact local model revision.
5. Replay labeled VAD fixtures and calibrate thresholds/timings without using the test split.
6. After a real classifier exists, validate artifact compatibility, then evaluate held-out wake-word
   audio, threshold sensitivity, confirmation, cooldown, rearm, assistant playback, and documented
   observation duration.
7. Run the bounded pipeline without playback, then with playback. Verify no speech, failures,
   cancellation, unauthorized tools, committed Core response semantics, and recovery.
8. Run real-time manual activation. Verify one capture stream, automatic endpoint, follow-up,
   conversation continuity, Ctrl+C/manual interruption, capture gating, reset, stale-audio discard,
   and microphone closure after termination.
9. Measure cold/warm short and long interactions. Use monotonic timestamps and report endpoint
   reference, STT/Core/TTS/playback timings, end-of-speech to playback-start latency, and total.
10. Sample resource contention in separate terminals, then execute a bounded repeated-interaction
    session. Record cleanup and memory trend; do not run an indefinite stress test.

## Endpoint and STT physical comparison

Use one consented, held-out recording set for every comparison. Include short commands, natural
mid-sentence pauses, continuous speech near the maximum duration, quiet speech, and controlled
background noise. Keep the microphone, position, system gain, capture format, corpus split, and
machine load fixed. Record exact model revisions and environment values; store private audio and
transcripts outside Git.

1. Establish the current VAD settings as the baseline. Replay the same labeled recordings and record
   onset error, endpoint delay, endpoint reason, retained pre/post-roll, unconfirmed candidates,
   fixed-boundary contact, residual frames, and discontinuities.
2. Compare one VAD parameter family at a time on the calibration split: speech/end thresholds,
   minimum speech, minimum silence, pre-roll, then post-roll. Do not promote a value that improves
   clipping at the cost of unacceptable false speech or misses. Confirm the candidate once on the
   untouched test split.
3. Run Faster Whisper Base and Small over the identical endpointed PCM, using CPU INT8, Portuguese,
   beam size 1, four threads, the same cold/warm schedule, and the same concurrent-Ollama condition.
   Compare raw/normalized WER and CER, empty results, trailing speech timestamp gaps, latency, RTF,
   memory, and CPU. Do not infer missing words from timestamp gaps alone; review the consented
   reference and audio when a gap or error differs.
4. Repeat the selected VAD/model pair through bounded capture and real-time half-duplex interaction.
   Report results separately and retain the existing defaults until the physical evidence and
   maintainer review justify a configuration or model change.

Resource observation commands:

```bash
watch -n 1 nvidia-smi
watch -n 1 ollama ps
watch -n 1 free -h
watch -n 1 "ps -o pid,pcpu,rss,etime,cmd -C ollama -C piper -C python3"
```

## Offline procedure

Verify the installed Ollama version's local-only configuration before relying on
`OLLAMA_NO_CLOUD=1`. Stop if `ollama` still reports cloud enabled. The maintainer disconnects the
network manually; Kosmos must not change firewall, service, or network state.

```bash
export OLLAMA_NO_CLOUD=1
systemctl --user show ollama --property=Environment 2>/dev/null || \
  systemctl show ollama --property=Environment
ollama list
ollama ps
uv run --offline --no-sync kosmos-benchmark --suite quick --live \
  --output benchmark-results/core-offline-quick
uv run --offline --no-sync kosmos-voice-benchmark --suite offline \
  --live-interaction --authorize-hardware \
  --output benchmark-results/voice-offline
```

Confirm local Ollama, Faster Whisper, Silero, Piper, and wake-word paths; no download attempt; no
external endpoint; no fallback; no required account; and successful local interaction. A simulated
network restriction is not equivalent to a physically disconnected host.

## Acceptance record

Implementation acceptance requires automated tests, Ruff, lock checks, documentation, unchanged
branding hashes, and no critical defect. Physical acceptance requires actual microphone/output,
real component inference, integrated interaction, endpoint, continuity, interruption, shutdown,
offline, and resource evidence. Product acceptance separately requires maintainer approval of
native pt-BR, masculine identity, controlled cadence, diction, pauses, volume, responsiveness, and
wake-word reliability.

Record each item as implemented, automatically tested, simulated, physically validated, manually
approved, pending, or deferred. The initial manual-activation, half-duplex milestone is closed for
continued intelligence development, but Stage 02 still lacks physical and product approval until
the applicable deferred items have evidence. Acoustic barge-in and incremental synthesis remain
outstanding capabilities. See the concise [Voice Foundation Closure resume
checklist](voice-foundation-closure.md#resume-checklist) before restarting this procedure.
