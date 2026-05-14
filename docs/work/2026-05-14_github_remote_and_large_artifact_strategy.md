# 2026-05-14 GitHub remote and large artifact strategy

## What was done

- Configured Git remote:

```text
origin https://github.com/ElaineLiuyr/USS.git
```

- Checked remote access with `GIT_TERMINAL_PROMPT=0 git ls-remote --heads origin`; the command returned without prompting for credentials.
- Added `docs/release_artifacts/large_artifact_manifest.csv`.
- Added `docs/release_artifacts/upload_strategy.md`.
- Added executable packaging helper `scripts/package_review_artifacts.sh`.
- Updated `.gitignore` so generated release archives and SHA files are not committed accidentally.
- Updated `README.md`, `docs/review_artifact_manifest.md`, `list.md` and `log_work.md`.

## Release strategy

- Keep source, configs, small literature tables, manuscript files and small summary tables in Git.
- Upload generated datasets, virtual worlds, checkpoints, full result tree and figures as a GitHub Release asset.
- Recommended release tag: `review-artifact-v1`.
- Recommended asset names:
  - `uss_review_artifacts_v1.tar.gz`
  - `uss_review_artifacts_v1.tar.gz.sha256`

## Local sizes

- `data/single_bubble/`: 181 MB
- `data/virtual_worlds/`: 280 MB
- `models/`: 19 MB
- `results/`: 138 MB
- `figures/`: 22 MB
- total local artifact tree checked: about 634 MB

## Remaining actions

- Select final code and data licenses.
- Run `bash scripts/package_review_artifacts.sh` when ready to create the archive.
- Push the Git repository to GitHub.
- Create GitHub Release `review-artifact-v1` and upload the archive and SHA256 file.
- Run a clean-clone test using the downloaded release asset.
