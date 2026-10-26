"""Test-wide setup that runs before any test module is imported."""

import os

# app.main builds the app at import time and Settings requires both keys, so
# placeholders must exist before collection. Real values are never needed:
# no test calls a provider.
for _name in ("DIAGNOSIS_GEMINI_API_KEY", "DIAGNOSIS_OPENAI_API_KEY"):
    os.environ.setdefault(_name, "test-placeholder")
