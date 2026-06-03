#!/usr/bin/env sh
set -e

check_python() {
    for cmd in python3 python; do
        if command -v "$cmd" > /dev/null 2>&1; then
            ver=$("$cmd" -c "import sys; print(sys.version_info[:2])" 2>/dev/null)
            ok=$("$cmd" -c "import sys; print(sys.version_info >= (3,9))" 2>/dev/null)
            if [ "$ok" = "True" ]; then
                echo "$cmd"
                return 0
            fi
        fi
    done
    return 1
}

echo "Checking Python..."
PYTHON=$(check_python) || {
    echo "Python 3.9 or newer is required. Install from https://python.org"
    exit 1
}
echo "  Found $($PYTHON --version 2>&1)"

DIR="$(cd "$(dirname "$0")/.." && pwd)"
echo "Installing from $DIR ..."
"$PYTHON" -m pip install -e "$DIR" --quiet

echo ""
echo "Done. Run 'delegate' from any terminal."
