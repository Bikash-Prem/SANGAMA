"""The committed OpenAPI spec must match the code (regenerate with scripts/export_openapi.py)."""

import subprocess
import sys


def test_openapi_has_no_drift():
    r = subprocess.run([sys.executable, "scripts/export_openapi.py", "--check"], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
