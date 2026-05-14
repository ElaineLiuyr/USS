#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUTDIR="${1:-${ROOT}/release_artifacts}"
ARCHIVE="${OUTDIR}/uss_review_artifacts_v1.tar.gz"
SHA_FILE="${ARCHIVE}.sha256"
MANIFEST="${OUTDIR}/review_artifact_file_manifest.csv"

mkdir -p "${OUTDIR}"

cd "${ROOT}"

printf 'path,size_bytes\n' > "${MANIFEST}"
for path in data/single_bubble data/virtual_worlds models results figures/draft; do
  if [[ -e "${path}" ]]; then
    find "${path}" -type f -printf '%p,%s\n' >> "${MANIFEST}"
  fi
done

tar \
  --exclude='__pycache__' \
  --exclude='*.pyc' \
  --exclude='*.aux' \
  --exclude='*.bbl' \
  --exclude='*.blg' \
  --exclude='*.log' \
  --exclude='*.out' \
  --exclude='*.spl' \
  --exclude='*.xdv' \
  --exclude='*.synctex.gz' \
  --exclude='docs/references/pdfs' \
  --exclude='docs/references/figures' \
  --exclude='docs/references/text' \
  --exclude='data/literature/digitization_crops' \
  -czf "${ARCHIVE}" \
  data/single_bubble \
  data/virtual_worlds \
  models \
  results \
  figures/draft

sha256sum "${ARCHIVE}" > "${SHA_FILE}"

echo "Wrote ${ARCHIVE}"
echo "Wrote ${SHA_FILE}"
echo "Wrote ${MANIFEST}"
