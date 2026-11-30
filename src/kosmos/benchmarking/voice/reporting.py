"""Privacy-safe terminal, JSON, and Markdown voice benchmark reports."""

import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path

from kosmos.benchmarking.models import BenchmarkStatus
from kosmos.benchmarking.voice.models import VoiceBenchmarkRun, VoiceScenarioResult


def render_voice_terminal(run: VoiceBenchmarkRun) -> str:
    measured = tuple(result for result in run.results if not result.warmup)
    counts = Counter(result.status for result in measured)
    lines = [
        "KOSMOS VOICE BENCHMARK",
        "",
        f"Suite: {run.config.suite.value}",
        f"Execution: {run.config.execution_mode.value}",
        f"Scenario catalog: {run.metadata.scenario_version}",
        "",
    ]
    for result in measured:
        lines.append(
            f"  {result.scenario_id} (run {result.repetition}) ..... {result.status.value}"
        )
    lines.extend(
        [
            "",
            "Summary",
            f"  Passed: {counts[BenchmarkStatus.PASS]}",
            f"  Failed: {counts[BenchmarkStatus.FAIL]}",
            f"  Errors: {counts[BenchmarkStatus.ERROR]}",
            f"  Skipped: {counts[BenchmarkStatus.SKIPPED]}",
            f"  Manual review: {counts[BenchmarkStatus.MANUAL_REVIEW]}",
            "",
            "Physical validation: NOT ESTABLISHED BY THIS REPORT",
            "Product approval: PENDING MAINTAINER REVIEW",
        ]
    )
    return "\n".join(lines)


def render_voice_markdown(run: VoiceBenchmarkRun) -> str:
    lines = [
        "# Kosmos Voice Benchmark",
        "",
        f"- Suite: `{run.config.suite.value}`",
        f"- Execution: `{run.config.execution_mode.value}`",
        f"- Started: `{run.metadata.started_at.isoformat()}`",
        f"- Scenario catalog: `{run.metadata.scenario_version}`",
        "",
        "## Results",
        "",
        "| Scenario | Run | Warm-up | Status | Reason |",
        "| --- | ---: | --- | --- | --- |",
    ]
    for result in run.results:
        reason = result.reason.replace("|", "\\|").replace("\n", " ")
        lines.append(
            f"| `{result.scenario_id}` | {result.repetition} | "
            f"{'yes' if result.warmup else 'no'} | {result.status.value} | {reason} |"
        )
    statistics_lines = _metric_statistics(run)
    if statistics_lines:
        lines.extend(("", "## Repeated measurements", "", *statistics_lines))
    lines.extend(
        (
            "",
            "## Evidence boundary",
            "",
            "Reports omit raw PCM and transcripts. Simulation validates only software-side "
            "benchmark behavior. Physical and subjective acceptance require maintainer evidence.",
            "",
            "**Stage 02 physical validation and product approval remain pending.**",
            "",
        )
    )
    return "\n".join(lines)


def export_voice_reports(run: VoiceBenchmarkRun, output_base: Path) -> tuple[Path, Path]:
    if not isinstance(output_base, Path):
        raise TypeError("output_base must be a Path")
    json_path = output_base.with_suffix(".json")
    markdown_path = output_base.with_suffix(".md")
    json_path.parent.mkdir(parents=True, exist_ok=True)
    with json_path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(_document(run), stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    try:
        with markdown_path.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(render_voice_markdown(run))
    except Exception:
        json_path.unlink()
        raise
    return json_path, markdown_path


def _document(run: VoiceBenchmarkRun) -> dict[str, object]:
    return {
        "schema_version": 1,
        "catalog_version": run.metadata.scenario_version,
        "execution_mode": run.config.execution_mode.value,
        "physical_validation": "not_established",
        "product_approval": "pending_maintainer_review",
        "config": {
            "suite": run.config.suite.value,
            "scenario_ids": list(run.config.scenario_ids),
            "repetitions": run.config.repetitions,
            "warmup_runs": run.config.warmup_runs,
            "hardware_authorized": run.config.hardware_authorized,
        },
        "metadata": {
            "kosmos_version": run.metadata.kosmos_version,
            "python_version": run.metadata.python_version,
            "operating_system": run.metadata.operating_system,
            "started_at": run.metadata.started_at.isoformat(),
            "component_versions": dict(run.metadata.component_versions),
            "configuration": dict(run.metadata.configuration),
        },
        "results": [_result_document(result) for result in run.results],
    }


def _result_document(result: VoiceScenarioResult) -> dict[str, object]:
    return {
        "scenario_id": result.scenario_id,
        "category": result.category.value,
        "repetition": result.repetition,
        "warmup": result.warmup,
        "execution_mode": result.execution_mode.value,
        "status": result.status.value,
        "reason": result.reason,
        "metrics": dict(result.metrics),
        "checks": list(result.checks),
        "limitations": list(result.limitations),
    }


def _metric_statistics(run: VoiceBenchmarkRun) -> list[str]:
    grouped: dict[tuple[str, str], list[float]] = defaultdict(list)
    for result in run.results:
        if result.warmup:
            continue
        for name, value in result.metrics.items():
            if isinstance(value, int | float) and not isinstance(value, bool):
                grouped[(result.scenario_id, name)].append(float(value))
    lines: list[str] = []
    for (scenario, name), values in grouped.items():
        if len(values) < 2:
            continue
        lines.append(
            f"- `{scenario}.{name}`: n={len(values)}, min={min(values):.6g}, "
            f"max={max(values):.6g}, mean={statistics.fmean(values):.6g}, "
            f"median={statistics.median(values):.6g}"
        )
    return lines
