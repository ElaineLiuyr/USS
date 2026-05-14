# GitHub Remote and Large-Artifact Upload Strategy

Date: 2026-05-14

Configured remote:

```text
origin  https://github.com/ElaineLiuyr/USS.git
```

Remote connectivity check:

```bash
GIT_TERMINAL_PROMPT=0 git ls-remote --heads origin
```

The command completed without an authentication prompt in the current workspace.

## Recommended Release Layout

Use the Git repository for source code, configs, manuscript files, small extracted tables and summary CSV/Markdown files. Use a GitHub Release asset for generated datasets and model checkpoints.

Recommended release tag:

```text
review-artifact-v1
```

Recommended large artifact:

```text
uss_review_artifacts_v1.tar.gz
uss_review_artifacts_v1.tar.gz.sha256
```

The tarball should preserve repository-relative paths. After extracting it at the repository root, this command should pass:

```bash
python scripts/reproduce_all.py --config configs/reproduce_all.yaml --check-only
```

## Why Release Assets Instead of Git LFS

Git LFS is technically possible, but release assets are safer for review because:

- the current large local artifact tree is about 634 MB;
- generated files should not bloat normal Git history;
- reviewers can download one archive and extract it at the repository root;
- publisher PDFs and page images can remain excluded.

Git LFS can still be used later if the repository is intended to support frequent artifact updates. If Git LFS is used, track only generated datasets/checkpoints, not publisher PDFs.

## Files to Keep in Git

Keep these in the ordinary Git repository:

- `src/`
- `scripts/`
- `configs/`
- `README.md`
- `environment.yml`
- `docs/`
- `manuscript/`
- `data/literature/*.csv`
- `data/literature/extracted/*.csv`
- small `results/**/*.csv` and `results/**/*.md` already tracked
- manuscript-facing figures already tracked under `figures/draft/`

## Files to Upload as Release Assets

The large release archive should include:

```text
data/single_bubble/
data/virtual_worlds/
models/
results/
figures/draft/
```

This is intentionally broader than the minimal prerequisites listed in `configs/reproduce_all.yaml`, because figure and diagnostic scripts can depend on supporting split files, panel-data files and intermediate summaries that are not all listed as explicit prerequisites.

Do not include:

```text
docs/references/pdfs/
docs/references/figures/
docs/references/text/
data/literature/digitization_crops/
PDF/
```

These are either copyrighted publisher files or derived page/crop images that are not required for artifact-mode reproduction.

## Packaging Command

From the repository root:

```bash
bash scripts/package_review_artifacts.sh
```

This creates:

```text
release_artifacts/uss_review_artifacts_v1.tar.gz
release_artifacts/uss_review_artifacts_v1.tar.gz.sha256
release_artifacts/review_artifact_file_manifest.csv
```

The archive can be tested locally:

```bash
mkdir -p /tmp/uss_artifact_test
git clone https://github.com/ElaineLiuyr/USS.git /tmp/uss_artifact_test/USS
cd /tmp/uss_artifact_test/USS
tar -xzf /path/to/uss_review_artifacts_v1.tar.gz
conda env create -f environment.yml
conda activate SNN
python scripts/reproduce_all.py --config configs/reproduce_all.yaml --check-only
```

## Upload Sequence

1. Confirm final code/data license choices.
2. Push source repository:

```bash
git push -u origin main
```

3. Create a GitHub release named `review-artifact-v1`.
4. Upload `uss_review_artifacts_v1.tar.gz` and `.sha256` as release assets.
5. In the release notes, state that the archive must be extracted at the repository root before running `scripts/reproduce_all.py`.
6. Run a clean-clone test and update `docs/review_artifact_manifest.md` with the final status.

## Current Status

- [x] Remote configured.
- [x] Root README exists.
- [x] Review artifact manifest exists.
- [x] Large-artifact manifest exists.
- [x] Packaging script prepared.
- [x] Local release archive generated at `release_artifacts/uss_review_artifacts_v1.tar.gz`.
- [x] Local SHA256 generated at `release_artifacts/uss_review_artifacts_v1.tar.gz.sha256`.
- [x] Local clean-clone check-only run completed after extracting the local archive.
- [ ] Code license selected.
- [ ] Data license selected.
- [ ] Source pushed to GitHub. A non-interactive push attempt on 2026-05-14 failed because no GitHub HTTPS credentials were available in the current shell.
- [ ] Release archive uploaded.
- [ ] Clean-clone check-only run repeated from downloaded release asset.
