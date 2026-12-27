#!/bin/bash
set -euo pipefail
export APP_STAGE="$2"
python3 -m venv "$APP_STAGE/env"
if [[ -n "${KILN_WHEELS:-}" ]]; then
    "$APP_STAGE/env/bin/python" -m pip install --no-index --no-deps --find-links "$KILN_WHEELS" scons==4.9.1
else
    "$APP_STAGE/env/bin/python" -m pip install scons==4.9.1
fi
bash tests/ios/ci.sh "$1"
