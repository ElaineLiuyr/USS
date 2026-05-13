"""Reproduce the lightweight artifact pipeline for the LABP study.

The default mode intentionally treats expensive simulations and model training
as frozen inputs. It reruns manuscript figures, diagnostic tables, and summary
artifacts that should be fast enough for routine verification.
"""

from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
import os
from pathlib import Path
import subprocess
import sys
import time
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    args = parse_args()
    config_path = resolve_path(args.config)
    cfg = load_yaml(config_path)

    outdir = resolve_path(cfg["outputs"]["outdir"])
    outdir.mkdir(parents=True, exist_ok=True)
    manifest_path = resolve_path(cfg["outputs"]["manifest_csv"])
    summary_path = resolve_path(cfg["outputs"]["summary_md"])

    selected_only = parse_id_list(args.only)
    selected_skip = parse_id_list(args.skip)
    stop_on_error = bool(cfg["run"].get("stop_on_error", True)) and not args.continue_on_error

    rows: list[dict[str, Any]] = []
    started_at = now_iso()
    git_commit = git_value(["rev-parse", "--short", "HEAD"])
    git_dirty = bool(git_value(["status", "--short"]))

    print(f"Reproduce run: {cfg['run']['name']}")
    print(f"Config: {config_path.relative_to(ROOT)}")
    print(f"Python: {sys.executable}")
    print(f"Git: {git_commit or 'unknown'} dirty={git_dirty}")

    prereq_failed = False
    for item in cfg.get("prerequisites", []):
        row = check_path_record(
            stage="prerequisite",
            item_id=item["id"],
            path=resolve_path(item["path"]),
            description=item.get("description", ""),
            expensive=bool(item.get("expensive_to_regenerate", False)),
        )
        rows.append(row)
        if row["status"] != "ok":
            prereq_failed = True
            print(f"[missing] prerequisite {item['id']}: {item['path']}")

    if prereq_failed and stop_on_error:
        write_manifest(manifest_path, rows)
        write_summary(
            summary_path=summary_path,
            cfg=cfg,
            rows=rows,
            started_at=started_at,
            finished_at=now_iso(),
            git_commit=git_commit,
            git_dirty=git_dirty,
            mode="failed_prerequisite",
        )
        print(f"Stopped because at least one prerequisite is missing. Wrote {summary_path}")
        return 1

    for step in cfg.get("steps", []):
        step_id = step["id"]
        if selected_only and step_id not in selected_only:
            continue
        if step_id in selected_skip:
            rows.append(skip_record(step, "skipped_by_user"))
            continue

        if args.check_only:
            row = check_step_outputs(step, "check_only")
        elif args.dry_run:
            row = planned_record(step)
        else:
            row = run_step(step, stop_on_error=stop_on_error)
        rows.append(row)

        status = row["status"]
        elapsed = row.get("elapsed_s", "")
        print(f"[{status}] {step_id} elapsed_s={elapsed}")
        if status != "ok" and stop_on_error and not args.dry_run:
            break

    for path_string in cfg.get("expected_artifacts", []):
        rows.append(
            check_path_record(
                stage="expected_artifact",
                item_id=path_string,
                path=resolve_path(path_string),
                description="Expected manuscript artifact.",
                expensive=False,
            )
        )

    finished_at = now_iso()
    write_manifest(manifest_path, rows)
    write_summary(
        summary_path=summary_path,
        cfg=cfg,
        rows=rows,
        started_at=started_at,
        finished_at=finished_at,
        git_commit=git_commit,
        git_dirty=git_dirty,
        mode="check_only" if args.check_only else "dry_run" if args.dry_run else cfg["run"].get("mode", "artifact"),
    )
    print(f"Wrote {manifest_path}")
    print(f"Wrote {summary_path}")

    failures = [row for row in rows if row["status"] not in {"ok", "planned", "skipped"}]
    return 1 if failures else 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/reproduce_all.yaml")
    parser.add_argument("--check-only", action="store_true", help="Only check prerequisites and expected outputs.")
    parser.add_argument("--dry-run", action="store_true", help="Print planned steps without running commands.")
    parser.add_argument("--only", default="", help="Comma-separated step IDs to run.")
    parser.add_argument("--skip", default="", help="Comma-separated step IDs to skip.")
    parser.add_argument("--continue-on-error", action="store_true", help="Run remaining steps after a failure.")
    return parser.parse_args()


def load_yaml(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def parse_id_list(value: str) -> set[str]:
    return {item.strip() for item in value.split(",") if item.strip()}


def resolve_path(path: str | os.PathLike[str]) -> Path:
    candidate = Path(path)
    if candidate.is_absolute():
        return candidate
    return ROOT / candidate


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def git_value(args: list[str]) -> str:
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=ROOT,
            check=False,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
    except OSError:
        return ""
    return result.stdout.strip()


def file_metadata(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"exists": False, "size_bytes": 0, "mtime_utc": ""}
    stat = path.stat()
    return {
        "exists": True,
        "size_bytes": stat.st_size,
        "mtime_utc": datetime.fromtimestamp(stat.st_mtime, timezone.utc).replace(microsecond=0).isoformat(),
    }


def check_path_record(
    stage: str,
    item_id: str,
    path: Path,
    description: str,
    expensive: bool,
) -> dict[str, Any]:
    meta = file_metadata(path)
    rel_path = relative(path)
    status = "ok" if meta["exists"] and meta["size_bytes"] > 0 else "missing"
    return {
        "stage": stage,
        "id": item_id,
        "status": status,
        "command": "",
        "path": rel_path,
        "outputs": rel_path,
        "missing_outputs": "" if status == "ok" else rel_path,
        "elapsed_s": "",
        "size_bytes": meta["size_bytes"],
        "mtime_utc": meta["mtime_utc"],
        "description": description,
        "notes": "expensive_to_regenerate" if expensive else "",
        "stdout_tail": "",
        "stderr_tail": "",
    }


def skip_record(step: dict[str, Any], reason: str) -> dict[str, Any]:
    return {
        "stage": "step",
        "id": step["id"],
        "status": "skipped",
        "command": command_string(step),
        "path": "",
        "outputs": join_paths(step.get("outputs", [])),
        "missing_outputs": "",
        "elapsed_s": "",
        "size_bytes": "",
        "mtime_utc": "",
        "description": step.get("description", ""),
        "notes": reason,
        "stdout_tail": "",
        "stderr_tail": "",
    }


def planned_record(step: dict[str, Any]) -> dict[str, Any]:
    return {
        "stage": "step",
        "id": step["id"],
        "status": "planned",
        "command": command_string(step),
        "path": "",
        "outputs": join_paths(step.get("outputs", [])),
        "missing_outputs": "",
        "elapsed_s": "",
        "size_bytes": "",
        "mtime_utc": "",
        "description": step.get("description", ""),
        "notes": "dry_run",
        "stdout_tail": "",
        "stderr_tail": "",
    }


def command(step: dict[str, Any]) -> list[str]:
    return [sys.executable, step["script"], *[str(arg) for arg in step.get("args", [])]]


def command_string(step: dict[str, Any]) -> str:
    return " ".join(command(step))


def reproducible_child_env() -> dict[str, str]:
    env = os.environ.copy()
    env.setdefault("MPLBACKEND", "Agg")
    env.setdefault("PYTHONHASHSEED", "0")
    env.setdefault("SOURCE_DATE_EPOCH", "1778544000")
    return env


def run_step(step: dict[str, Any], stop_on_error: bool) -> dict[str, Any]:
    start = time.perf_counter()
    cmd = command(step)
    result = subprocess.run(
        cmd,
        cwd=ROOT,
        check=False,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=reproducible_child_env(),
    )
    elapsed = time.perf_counter() - start
    output_status = output_check_status(step.get("outputs", []))
    missing = output_status["missing"]
    status = "ok" if result.returncode == 0 and not missing else "failed"
    notes = []
    if result.returncode != 0:
        notes.append(f"returncode={result.returncode}")
    if missing:
        notes.append("missing_outputs")
    if status != "ok" and stop_on_error:
        notes.append("stop_on_error")
    return {
        "stage": "step",
        "id": step["id"],
        "status": status,
        "command": " ".join(cmd),
        "path": "",
        "outputs": join_paths(step.get("outputs", [])),
        "missing_outputs": join_paths(missing),
        "elapsed_s": f"{elapsed:.3f}",
        "size_bytes": output_status["total_size_bytes"],
        "mtime_utc": "",
        "description": step.get("description", ""),
        "notes": "; ".join(notes),
        "stdout_tail": tail(result.stdout),
        "stderr_tail": tail(result.stderr),
    }


def check_step_outputs(step: dict[str, Any], note: str) -> dict[str, Any]:
    output_status = output_check_status(step.get("outputs", []))
    missing = output_status["missing"]
    return {
        "stage": "step",
        "id": step["id"],
        "status": "ok" if not missing else "missing",
        "command": command_string(step),
        "path": "",
        "outputs": join_paths(step.get("outputs", [])),
        "missing_outputs": join_paths(missing),
        "elapsed_s": "",
        "size_bytes": output_status["total_size_bytes"],
        "mtime_utc": "",
        "description": step.get("description", ""),
        "notes": note,
        "stdout_tail": "",
        "stderr_tail": "",
    }


def output_check_status(paths: list[str]) -> dict[str, Any]:
    missing = []
    total_size = 0
    for path_string in paths:
        path = resolve_path(path_string)
        meta = file_metadata(path)
        total_size += int(meta["size_bytes"])
        if not meta["exists"] or meta["size_bytes"] <= 0:
            missing.append(path_string)
    return {"missing": missing, "total_size_bytes": total_size}


def join_paths(paths: list[str]) -> str:
    return "; ".join(paths)


def relative(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def tail(text: str, max_lines: int = 20, max_chars: int = 3000) -> str:
    lines = text.strip().splitlines()
    value = "\n".join(lines[-max_lines:])
    if len(value) > max_chars:
        value = value[-max_chars:]
    return value


def write_manifest(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "stage",
        "id",
        "status",
        "command",
        "path",
        "outputs",
        "missing_outputs",
        "elapsed_s",
        "size_bytes",
        "mtime_utc",
        "description",
        "notes",
        "stdout_tail",
        "stderr_tail",
    ]
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row.get(key, "") for key in fieldnames})


def write_summary(
    summary_path: Path,
    cfg: dict[str, Any],
    rows: list[dict[str, Any]],
    started_at: str,
    finished_at: str,
    git_commit: str,
    git_dirty: bool,
    mode: str,
) -> None:
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    counts = count_statuses(rows)
    failed = [row for row in rows if row["status"] not in {"ok", "planned", "skipped"}]
    step_rows = [row for row in rows if row["stage"] == "step"]
    lines = [
        "# Reproduce All Artifact Run",
        "",
        f"- Run name: `{cfg['run']['name']}`.",
        f"- Mode: `{mode}`.",
        f"- Started UTC: `{started_at}`.",
        f"- Finished UTC: `{finished_at}`.",
        f"- Python: `{sys.executable}`.",
        f"- Git commit: `{git_commit or 'unknown'}`.",
        f"- Git dirty at start: `{git_dirty}`.",
        f"- Status counts: {', '.join(f'{key}={value}' for key, value in sorted(counts.items()))}.",
        "",
        "## Step Status",
        "",
        "| Step | Status | Elapsed s | Notes |",
        "|---|---:|---:|---|",
    ]
    for row in step_rows:
        lines.append(
            f"| `{row['id']}` | {row['status']} | {row.get('elapsed_s', '')} | {row.get('notes', '')} |"
        )
    lines.extend(["", "## Failed Or Missing", ""])
    if failed:
        lines.extend(
            [
                "| Stage | ID | Missing outputs | Notes |",
                "|---|---|---|---|",
            ]
        )
        for row in failed:
            lines.append(
                f"| {row['stage']} | `{row['id']}` | `{row.get('missing_outputs', '')}` | {row.get('notes', '')} |"
            )
    else:
        lines.append("No failed or missing artifacts.")
    lines.extend(
        [
            "",
            "## Scope",
            "",
            "This script refreshes lightweight figures, diagnostics, and summary tables. Expensive simulations and model training are treated as frozen inputs and checked as prerequisites.",
            "",
        ]
    )
    summary_path.write_text("\n".join(lines), encoding="utf-8")


def count_statuses(rows: list[dict[str, Any]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for row in rows:
        status = str(row["status"])
        counts[status] = counts.get(status, 0) + 1
    return counts


if __name__ == "__main__":
    raise SystemExit(main())
