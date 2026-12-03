# Voice Benchmark and Validation

## Status and evidence rules

Stage 02.8 Phase A provides a versioned scenario catalog, explicit execution provenance,
deterministic STT/PCM/wake-word metrics, bounded sampling, warm-up separation, privacy-safe JSON and
Markdown reporting, and a safe CLI. Automated tests use synthetic values only. Ubuntu physical
validation, model selection, calibration, acoustic review, offline proof, and final product
refinement belong to Phases B and C. They are explicitly deferred from the closed initial
manual-activation, half-duplex milestone and remain pending.

`SIMULATED` validates benchmark flow, classification, aggregation, and reporting. `LIVE_COMPONENT`
is reserved for an explicitly supplied real component/fixture executor. The default CLI does not
guess model paths and therefore records eligible live scenarios as `SKIPPED` until that executor
is configured. `LIVE_INTERACTION` requires `--authorize-hardware`; this authorizes only the selected
run and does not prove device availability. `MANUAL_REVIEW` never assigns subjective scores.

## Commands

```bash
uv run --no-sync kosmos-voice-benchmark --help
uv run --no-sync kosmos-voice-benchmark --list-scenarios
uv run --no-sync kosmos-voice-benchmark --suite quick --simulated
uv run --no-sync kosmos-voice-benchmark --suite components --simulated \
  --repetitions 3 --warm-up-runs 1 --output benchmark-results/voice-components-simulated
uv run --no-sync kosmos-voice-benchmark --suite voice_quality --manual-review \
  --output benchmark-results/voice-quality-scorecard
uv run --offline --no-sync kosmos-voice-evaluate \
  --manifest ../kosmos-voice-evaluation.json --validate-only
```

Scenario selection is bounded to its suite:

```bash
uv run --no-sync kosmos-voice-benchmark --suite components --simulated \
  --scenario stt_reference_corpus
```

Help and listing never import optional backends, load models, open a microphone, or play audio.
Reports refuse overwrite. They contain scalar metrics and checks, not raw PCM or transcripts. The
separate `kosmos-voice-evaluate` command is the explicitly authorized live Piper matrix. It
validates local hashes first, never downloads or plays audio, and writes WAV evidence only to a new
maintainer-selected directory outside Git.

## Suites and objective metrics

The catalog contains `quick`, `components`, `integration`, `realtime`, `performance`,
`voice_quality`, `calibration`, and `offline`. It covers audio integrity/channel policy, TTS,
cadence, subjective quality, STT and Base/Small comparison, VAD boundaries/calibration, wake word
and activation policy, orchestration, context, real-time lifecycle, manual interruption,
self-transcription prevention, latency, resource contention, and offline operation.

STT reports raw and normalized WER/CER. Normalization case-folds, normalizes punctuation and
whitespace, preserves accents, numbers, and underscores in technical identifiers, and does not
convert number words. PCM analysis reports frames, duration, peak, mean absolute amplitude, RMS,
silence, clipped samples, and clipping ratio. Wake-word evaluation reports the complete confusion
matrix, positive/negative denominators, observation hours, false rejection/acceptance rates, and
false accepts per hour only when observation duration is nonzero.

Repeated numeric metrics report count, minimum, maximum, mean, and median. Percentiles are omitted
because small default sample counts would make them misleading. Warm-ups remain visible but are
excluded. A live executor must use monotonic stage timestamps and distinguish physical speech end,
VAD endpoint, playback start, and actual audible output.

## Corpus, calibration, and comparison

STT evaluation requires consented human recordings with reference text, plus separately labeled
silence and non-speech. Include greetings, commands, questions, long sentences, technical terms,
numbers, dates, accents, mixed English, pace variation, pauses, low volume, noise, and background
speech. Synthetic TTS can provide controlled regression fixtures but cannot replace human speech.
Compare Faster Whisper Base and Small using the same held-out corpus, CPU INT8, language `pt`, beam
size 1, four configured threads, cold load, warm repetitions, and concurrent Ollama conditions.

VAD calibration must replay the same labeled audio across threshold/timing grids and report onset
error, endpoint delay, clipping, false speech, misses, pre/post-roll, discontinuities, and maximum
duration. Do not select thresholds from the test split. Wake-word evaluation must separate
speakers, sessions, sources, and synthetic voices across train/validation/test and report duration
alongside every rate. The provisional targets of FRR below 5% and false accepts below 0.5/hour are
targets, not achieved results.

## Privacy, security, and limitations

Recording and retention require consent. Keep private audio, transcripts, score streams, device
names, model files, and local paths outside Git. Reports are local, unencrypted files and must be
reviewed before sharing. Wake-word detection is not identity or authorization. Voice input cannot
bypass deterministic tool authorization. No benchmark downloads models, changes system volume,
changes microphone gain, disables networking, or invokes a paid/cloud fallback.

Capture gating is not acoustic echo cancellation. Acoustic barge-in and incremental synthesis
remain deferred. Simulation cannot establish resource consumption, real-time performance, model
quality, routing, microphone shutdown, or offline operation.
