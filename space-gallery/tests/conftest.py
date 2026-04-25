import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
from sqlmodel import Session, select, create_engine, SQLModel


@pytest.fixture(scope="session")
def test_engine():
    """Create an in-memory SQLite database for testing."""
    engine = create_engine("sqlite:///:memory:")
    SQLModel.metadata.create_all(engine)
    return engine


@pytest.fixture(autouse=True)
def setup_test_db(test_engine):
    """Replace the app's database engine with test engine."""
    import app.database
    original_engine = app.database.engine
    app.database.engine = test_engine
    
    yield
    
    # Restore original engine
    app.database.engine = original_engine
