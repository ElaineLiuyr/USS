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
- Generated the local review artifact archive:

```text
release_artifacts/uss_review_artifacts_v1.tar.gz
release_artifacts/uss_review_artifacts_v1.tar.gz.sha256
release_artifacts/review_artifact_file_manifest.csv
```

- The generated archive is 237 MB and contains 980 files plus the manifest header.
- SHA256:

```text
38d2fb5273edbdedbf72f2f5d5fd8408d6ce964c8c1030c989bb4cb9e7ce86f8
```
- Attempted non-interactive source push with `GIT_TERMINAL_PROMPT=0 git push -u origin main`; push did not complete because the current machine has no GitHub HTTPS credentials available.
- Completed a local clean-clone artifact check from commit `945fed0`: cloned the repository to `/tmp`, extracted the local review archive at the clone root, and ran `conda run -n SNN python scripts/reproduce_all.py --config configs/reproduce_all.yaml --check-only`.
- The local clean-clone check passed all 16 artifact-mode steps and reported `dirty=False`.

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
- Push the Git repository to GitHub from an authenticated shell or configure a GitHub token/SSH remote.
- Create GitHub Release `review-artifact-v1` and upload the archive and SHA256 file.
- After upload, repeat the clean-clone test using the downloaded release asset.
