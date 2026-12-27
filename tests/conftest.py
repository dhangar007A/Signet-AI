import pytest
from backend.db import Store
from backend.core.orchestrator import seed


@pytest.fixture
def s():
    store = Store(":memory:")
    seed(store)
    yield store
    store.db.close()
