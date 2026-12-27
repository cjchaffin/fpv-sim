#!/bin/bash
set -euo pipefail
export APP_STAGE="$2"
python3 -m venv "$APP_STAGE/env"
"$APP_STAGE/env/bin/python" -m pip install scons==4.9.1
bash tests/ios/ci.sh "$1"
