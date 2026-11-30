# Copy this file outside the repository, replace placeholders, and source it explicitly.
# Kosmos does not discover or load this file automatically.

export KOSMOS_VOICE_ENABLED=true
export KOSMOS_VOICE_INPUT_DEVICE=INPUT_DEVICE_INDEX
export KOSMOS_VOICE_OUTPUT_DEVICE=OUTPUT_DEVICE_INDEX

export KOSMOS_VAD_ENABLED=true
export KOSMOS_VAD_MODEL_PATH=/absolute/path/to/silero_vad.onnx
export KOSMOS_VAD_MODEL_SHA256=REVIEWED_LOWERCASE_SHA256

export KOSMOS_STT_ENABLED=true
export KOSMOS_STT_MODEL_PATH=/absolute/path/to/local/faster-whisper-model
export KOSMOS_STT_LANGUAGE=pt

export KOSMOS_TTS_ENABLED=true
export KOSMOS_TTS_PIPER_EXECUTABLE=/absolute/path/to/piper
export KOSMOS_TTS_MODEL_PATH=/absolute/path/to/pt-BR-razo-medium.onnx
export KOSMOS_TTS_CONFIG_PATH=/absolute/path/to/pt-BR-razo-medium.onnx.json
export KOSMOS_TTS_MODEL_SHA256=REVIEWED_LOWERCASE_SHA256
export KOSMOS_TTS_CONFIG_SHA256=LOCALLY_CALCULATED_LOWERCASE_SHA256
export KOSMOS_TTS_VOLUME=0.50
export KOSMOS_TTS_SYNTHESIS_VOLUME=1.0
export KOSMOS_TTS_OUTPUT_CHANNELS=1

export KOSMOS_OLLAMA_MODEL=qwen3.5:4b
