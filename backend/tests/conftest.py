import os
from pathlib import Path

import pytest


_SUPABASE_INTEGRATION_TESTS = {
    "test_analysis.py",
    "test_auth.py",
    "test_document_upload.py",
    "test_knowledge_retrieval.py",
    "test_tenant_isolation.py",
}


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    if os.environ.get("RUN_SUPABASE_INTEGRATION_TESTS") == "1":
        return

    skip = pytest.mark.skip(
        reason=(
            "Requires an isolated Supabase test project; set "
            "RUN_SUPABASE_INTEGRATION_TESTS=1 to enable"
        )
    )
    for item in items:
        if Path(str(item.path)).name in _SUPABASE_INTEGRATION_TESTS:
            item.add_marker(skip)
