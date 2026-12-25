#!/usr/bin/env bash
# Rebuild the whole Stage 1 project: dataset, models, notebook, HTML, slides.
# Run from anywhere:  bash scripts/run_all.sh
#
# Use a Python that has the packages in scripts/requirements.txt (for example a venv):
#   PYTHON=/path/to/venv/bin/python bash scripts/run_all.sh
# The notebook kernel must use the same Python (so scikit-learn is visible).
# If needed, register a kernel once and pass its name:
#   /path/to/venv/bin/python -m ipykernel install --user --name dss301 --display-name "DSS301 Python"
#   PYTHON=/path/to/venv/bin/python KERNEL=dss301 bash scripts/run_all.sh
set -euo pipefail

cd "$(dirname "$0")/.."

PY="${PYTHON:-python3}"
KERNEL="${KERNEL:-}"
KERNEL_ARG=()
if [ -n "$KERNEL" ]; then
  KERNEL_ARG=(--ExecutePreprocessor.kernel_name="$KERNEL")
fi

echo "[1/5] Build cleaned dataset (Steps 1-3)"
"$PY" build_stage1_dataset.py

echo "[2/5] Run EDA and models (Steps 4-6)"
"$PY" stage1_eda_models.py

echo "[3/5] Execute notebook in place"
"$PY" -m nbconvert --to notebook --execute --inplace \
  --ExecutePreprocessor.timeout=600 "${KERNEL_ARG[@]}" DSS301_Final_Project_Stage1.ipynb

echo "[4/5] Export notebook to HTML"
"$PY" -m nbconvert --to html DSS301_Final_Project_Stage1.ipynb

echo "[5/5] Build slide deck"
"$PY" scripts/make_slides.py

echo "Done. Outputs are in outputs/ and the deck is DSS301_Stage1_Slides.pptx."
