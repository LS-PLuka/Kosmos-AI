# Kosmos Voice Product Specification

## Status

This specification preserves the product voice independently of the current Piper/Razo
implementation. Stage 02.8 benchmark infrastructure and deterministic metrics are implemented and
automatically tested. The definitive voice, real models, thresholds, physical interaction,
acoustic quality, offline operation, and product acceptance remain pending maintainer evidence.

## Voice identity

Kosmos should sound like a Brazilian adult man, approximately 28–35 years old, with a moderately
deep timbre, native Brazilian Portuguese pronunciation, clear diction, calm confidence, balanced
expression, and controlled, moderately slow cadence. Pauses should follow ideas and sentence
boundaries. Long explanations must remain comfortable and intelligible. The voice must not imitate
an actor, exaggerate depth, sound elderly, use a foreign accent, or add a robotic effect.

The semantic product preferences are:

- locale: `pt-BR`;
- vocal identity: masculine adult;
- rate: deliberate and moderately slow, subject to listening approval;
- pauses: natural boundaries between ideas;
- gain: neutral by default and independent from speaking rate; and
- delivery: calm, confident, clear, concise, and naturally expressive.

These are preferences, not guarantees. Every provider must declare which controls it supports and
how it maps them. Unsupported controls remain explicit; adapters must not silently apply a second
gain or rate transform.

## Current provider mapping

The current Piper adapter exposes `length_scale` and synthesis volume. Product cadence maps
provisionally to `KOSMOS_TTS_LENGTH_SCALE`; `1.00`, `1.05`, `1.10`, `1.15`, and `1.25` must be compared
using the same corpus. The values are meaningful only within Piper and are not transferable to
another engine. `KOSMOS_TTS_VOLUME` is the output-policy gain, while
`KOSMOS_TTS_SYNTHESIS_VOLUME` is Piper's synthesis control. They must not be treated as one control
or applied twice.

A new provider-independent runtime object is deliberately deferred. Only one production adapter
exists, and a semantic abstraction would currently imply unsupported guarantees. A future adapter
must document its locale, voice selection, rate, gain, pause, and prosody capabilities against the
semantic preferences above before a shared runtime profile is introduced.

## Known limitations

Razo is technically functional but not approved because physical review found non-native-sounding
Brazilian Portuguese and cadence that was too fast. Acoustic barge-in and incremental synthesis
are not implemented. Capture gating is self-transcription prevention, not acoustic echo
cancellation. None of these limitations may be converted to an acceptance result by simulation.
