# Voice Model and Cadence Evaluation

## Decision boundary

No definitive Kosmos voice, synthesis engine, or cadence has been selected. This review was updated
on 2026-12-03. Source pages can establish repository identity, revision, declared locale, model
metadata, and stated dataset or code license. A local hash can establish that an acquired artifact
is the recorded artifact. Neither source review nor synthetic metrics establishes naturalness,
Brazilian authenticity, perceived gender, pronunciation, cadence, comfort, or product fit; those
remain physical maintainer judgments.

The current Razo voice and `KOSMOS_TTS_LENGTH_SCALE=1.25` remain unchanged baselines. The evaluation
tool never downloads a model, plays audio, changes configuration defaults, selects a winner, or
invokes a network service.

## Controlled Piper candidates

The first physical comparison is Razo against `pt_BR-cadu-medium`, `pt_BR-faber-medium`, and
`pt_BR-jeff-medium`. All four use the existing external Piper boundary. The official candidate
cards declare pt-BR, one speaker, medium quality, 22,050 Hz, and Piper 1.5 or newer compatibility.
The approximately 63 MB ONNX candidates remain suitable for CPU/offline measurement, but target
hardware performance and concurrent Ollama impact are not yet measured.

The upstream Piper voice history changed in November 2026. Do not evaluate an unpinned `main` copy
or reuse an old hash under the same file name:

| Voice | Pinned source | Verified provenance and license facts | Pending before synthesis or distribution |
| --- | --- | --- | --- |
| Razo baseline | `Lucasllfs/Razo-piper-voice` revision `9fd8930ed8da7a3edc086a0da8eec786d1ebce70` | repository declares MIT; ONNX page publishes SHA-256 `91c815ae67edd7fbdd37925e3639a6c3dc5f57e58034223caac2a5ec5ecf548f`; card declares pt-BR, one masculine speaker and 22,050 Hz | config SHA-256 must be calculated locally; dataset source, recording license, complete base chain, consent, voice rights, and redistribution remain unresolved |
| Cadu | `rhasspy/piper-voices` revision `0ca208afc2a2ee102b1e961e72e0a7e4907be3d0` | current card declares a CC0 voice dataset and fine-tuning from the CC0 `rdh` base; Piper commercial-use review lists this exact medium voice | record SHA-256 for the ONNX and JSON actually acquired; preserve the pinned `MODEL_CARD`; model-weight and generated-audio legal conclusions are not granted by Piper |
| Faber | same pinned revision | current card declares a CC0 voice dataset and fine-tuning from `hifi_tts_92`, whose recordings are CC BY 4.0; Piper commercial-use review lists this exact medium voice | record both local SHA-256 values; preserve both attribution chain and `MODEL_CARD`; complete redistribution review remains pending |
| Jeff | same pinned revision | current card declares a CC0 voice dataset and fine-tuning from the CC0 `rdh` base; Piper commercial-use review lists this exact medium voice | record both local SHA-256 values and preserve `MODEL_CARD`; complete redistribution review remains pending |

The candidate revision is after the Cadu/Jeff retrain (`cf910fb...`), the Faber retrain
(`2f358b6...`), and the candidate JSON metadata update (`0ca208a...`). Hashes published or recorded
for the older Lessac-derived files do not identify these retrained artifacts. The checked-in
manifest example therefore intentionally leaves candidate hashes as placeholders. Physical work
must stop until the maintainer calculates and records the SHA-256 of every local ONNX and adjacent
JSON file.

Primary sources:

- Piper engine release: <https://github.com/OHF-Voice/piper1-gpl/releases/tag/v1.8.0>
- voice model and licensing guidance: <https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/LICENSING.md>
- reviewed recording chains: <https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/COMMERCIAL_USE.md>
- candidate retrain: <https://huggingface.co/rhasspy/piper-voices/commit/cf910fb59f1d79ab3b625a63993a108751c6c25d>
- Faber retrain: <https://huggingface.co/rhasspy/piper-voices/commit/2f358b6>
- candidate metadata revision: <https://huggingface.co/rhasspy/piper-voices/commit/0ca208afc2a2ee102b1e961e72e0a7e4907be3d0>
- Razo pinned tree: <https://huggingface.co/Lucasllfs/Razo-piper-voice/tree/9fd8930ed8da7a3edc086a0da8eec786d1ebce70>

Piper is GPL-3.0-or-later and remains separately installed. Piper explicitly states that it grants
no license over voice weights and that whether weights derive from recordings is unsettled. Dataset
license, engine license, weight rights, speaker/voice rights, generated-audio rights, and Kosmos
distribution compatibility are separate reviews.

## Corpus and cadence matrix

The versioned `pt_br_voice_cadence_v1` corpus is stored in
`src/kosmos/benchmarking/voice/tts_corpus.json`. Its ten equal-text items cover conversational
answers, uncertainty, technical terms, diagnostics, dates, decimals, versions, punctuation,
contrast, dry humor, and a longer reasoning sentence. Every candidate receives the exact UTF-8
source text without candidate-specific substitutions.

Every Piper voice is synthesized at length scales `1.00`, `1.05`, `1.10`, `1.15`, and `1.25`.
Piper synthesis volume and backend-independent output gain stay at `1.0`; output remains mono at
the model sample rate. The runner records the corpus hash, engine and artifact hashes, source
revisions, process duration, audio duration, RTF, approximate text-based WPM, sample rate, peak,
clipped samples, and clipping ratio. WPM is a comparison aid, not an acoustic cadence judgment.

The blank scorecard requests 1–5 maintainer scores for pt-BR authenticity, pronunciation,
naturalness, cadence, pauses, listening comfort, and Kosmos fit, plus notes. Scores are never
prepopulated or aggregated automatically. Listen at a fixed comfortable system level, use the same
output device and machine load, alternate candidates to reduce order fatigue, and take breaks.

## Evaluation tooling

Copy `docs/development/voice-evaluation-manifest.example.json` outside the repository. Replace every
placeholder with the reviewed absolute path, full immutable revision, and locally calculated
lowercase SHA-256. The JSON config must be adjacent to its ONNX as `MODEL.onnx.json`, matching the
Piper 1.8 behavior already enforced by the adapter.

Validation reads and hashes local files but does not synthesize or play audio:

```bash
uv run --offline --no-sync kosmos-voice-evaluate \
  --manifest ../kosmos-voice-evaluation.json --validate-only
```

The explicit synthesis command creates a new output directory and refuses overwrite:

```bash
uv run --offline --no-sync kosmos-voice-evaluate \
  --manifest ../kosmos-voice-evaluation.json \
  --authorize-synthesis \
  --output ../kosmos-voice-evaluation-results
```

It produces 200 WAV files (4 voices × 5 scales × 10 texts), `evaluation.json`, and a blank
`scorecard.csv`. It does not play them. Keep results outside Git: audio and local paths may be
private, and the generated files can be large. Run one controlled matrix with Ollama idle, then a
second matrix while the approved local LLM benchmark runs; record CPU, RSS, GPU/VRAM if present,
temperature/throttling, and elapsed time separately because the tool does not claim OS-level
resource attribution.

## Alternative local neural engines

No alternative is ready for integration. This is a research queue, not an implementation plan:

| Engine/model | Verified facts | Hardware and compatibility assessment | Current disposition |
| --- | --- | --- | --- |
| `sherpa-onnx` with converted Piper VITS | Apache-2.0 engine, offline ONNX runtime, documents Piper model conversion and supports CPU/embedded platforms | could reduce runtime/distribution friction, but uses the same voice model and cannot by itself improve naturalness; conversion equivalence, hashes, cadence controls, Python 3.12 packaging, memory, and concurrent Ollama behavior are unverified | runtime experiment only after the Piper voice audition, not a voice candidate |
| Meta `facebook/mms-tts-por` | VITS, generic Portuguese `por`, 36.3 million parameters, local Transformers/PyTorch inference, CC BY-NC 4.0 | no pt-BR or masculine-product identity is established; heavier Python/runtime footprint than current ONNX process and CPU/GPU contention are unmeasured | not shortlisted; license and locale fit are weak |
| Coqui XTTS-v2 | documentation lists Portuguese, local inference, 24 kHz output, CPML model license, terms acceptance, and voice-cloning capability | substantially larger PyTorch stack and likely greater CPU/GPU/RAM contention; documentation does not establish native pt-BR quality; cloning is unnecessary and prohibited for identifiable people in this evaluation | not shortlisted; licensing, resource fit, and privacy review required first |

Sources: <https://github.com/k2-fsa/sherpa-onnx>,
<https://github.com/k2-fsa/sherpa/blob/master/docs/source/onnx/tts/piper.rst>,
<https://huggingface.co/facebook/mms-tts-por>, and
<https://github.com/coqui-ai/TTS/blob/dev/docs/source/models/xtts.md>.

The provisional shortlist is therefore Cadu, Faber, and Jeff on Piper 1.8.0, with Razo only as the
known baseline. No ordering implies quality. Promotion requires the complete physical scorecard,
objective target-hardware evidence, license/provenance approval, and a separate maintainer decision.
