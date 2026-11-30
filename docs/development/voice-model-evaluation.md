# Voice Model Evaluation

## Decision boundary

No definitive Kosmos voice has been selected. This document records research available on
2026-11-30 and defines a reproducible listening procedure. Repository documentation and model
cards can establish identity, file size, locale label, and stated license; only local measurement
can establish speed and resource use, and only maintainer listening can establish accent, gender
presentation, cadence, timbre, comfort, and product fit.

## Candidates to audition

The first comparison should use Piper `pt_BR-cadu-medium`, `pt_BR-faber-medium`, and
`pt_BR-jeff-medium`. The official Piper catalog identifies each as Brazilian Portuguese,
single-speaker, medium-quality ONNX, approximately 63.2 MB, suitable for local inference. Piper's
current commercial-use documentation lists these three recording datasets as CC0, but the exact
downloaded `MODEL_CARD`, complete training chain, engine license, revision, SHA-256, and
redistribution plan must still be reviewed. The current Piper engine is GPL-3.0-or-later and is
kept as a separately installed process.

Official sources:

- Piper engine and maintenance status: <https://github.com/OHF-Voice/piper1-gpl>
- supported locales and voice warnings: <https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/VOICES.md>
- engine and voice licensing guidance: <https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/LICENSING.md>
- recording-chain review: <https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/COMMERCIAL_USE.md>
- versioned voice catalog and sizes: <https://huggingface.co/rhasspy/piper-voices/blob/main/voices.json>

These candidates have low integration complexity because the existing external-process adapter
already accepts Piper ONNX plus adjacent JSON metadata, supports CPU/offline execution, and maps
Piper `length_scale`. Their apparent gender, Brazilian authenticity, quality, and suitability are
unknown until listening. Samples in the official repository are discovery aids, not approval.

Secondary research candidates are not currently recommended for integration:

| Model | Verified facts | Blocking uncertainty |
| --- | --- | --- |
| `facebook/mms-tts-por` | Portuguese MMS VITS, local weights around 145 MB, CC BY-NC 4.0 model card | `por` does not establish Brazilian Portuguese, masculine identity is unverified, PyTorch integration is materially heavier, and speed/control are unmeasured |
| Coqui `XTTS-v2` | model card lists Portuguese among 17 languages, 24 kHz, offline-capable code, Coqui Public Model License | model card does not establish native pt-BR quality, voice cloning is unnecessary and adds consent/privacy risk, target-hardware resource fit and rate control are unverified |

Sources: <https://huggingface.co/facebook/mms-tts-por> and
<https://huggingface.co/coqui/XTTS-v2>. Neither candidate should be downloaded or integrated
without a separate dependency, license, resource, and privacy approval. No mandatory cloud or paid
candidate is eligible for the core backend.

## Equal comparison corpus

Every engine and configuration receives exactly the same source text. Provider-specific
pronunciation preprocessing must be recorded and must not silently change meaning.

1. `Bom dia, senhor. Estou à sua disposição.`
2. `Sou Kosmos, seu assistente pessoal. Estou aqui para facilitar as coisas.`
3. `Identifiquei uma possível falha na conexão com o banco de dados. Recomendo verificar os logs da aplicação.`
4. `Não seria minha primeira escolha, senhor. Acredito que temos uma alternativa melhor.`
5. `Funcionou de primeira. Um acontecimento relativamente raro na engenharia de software.`
6. `Atenção, senhor. Recomendo interromper essa operação imediatamente.`
7. `Ainda não tenho informações suficientes para confirmar essa hipótese.`
8. `Analisei as informações disponíveis. Primeiro, precisamos confirmar a origem da falha. Depois disso, podemos comparar as alternativas com calma e escolher a opção mais segura, sem interromper os serviços que continuam funcionando.`
9. `Em 30 de novembro de 2026, a API em Python consultou PostgreSQL, Docker, Kubernetes, GitHub, Spring Boot, Java e AWS. A CPU permaneceu disponível, enquanto a GPU processou 3.142 itens.`

## Cadence matrix and scorecard

For every Piper candidate, synthesize all texts at length scales `1.00`, `1.15`, `1.25`, and
`1.35`, with both gains at `1.0`. Record process duration, audio duration, RTF, sample rate, peak,
clipping, and approximate text-based words per minute. WPM is only a comparison aid and does not
measure pauses, rhythm, phonemes, or perceived cadence.

The maintainer assigns 1–5 scores for Brazilian Portuguese authenticity, pronunciation, clarity,
naturalness, cadence, speaking speed, pauses, timbre, expressiveness, listening comfort, and
overall Kosmos compatibility. Add free-form observations and a final preference rank. Never
prepopulate subjective scores. Compare equivalent texts and conditions; do not aggregate candidates
with missing samples into a misleading ranking.

The first audition order is Cadu, Faber, and Jeff, with Razo retained only as the known provisional
baseline. This is a comparison recommendation, not a voice selection.
