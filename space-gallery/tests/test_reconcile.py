import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
from unittest.mock import patch, MagicMock
from sqlmodel import Session, select
from app.database import engine
from app.models import ImageEntry, SourceConfig
from app.services.reconcile import reconcile


class TestReconcileService:
    @patch('app.services.reconcile._reconcile_plugin')
    def test_reconcile_runs_enabled_sources(self, mock_plugin):
        """Test that reconcile only runs enabled sources."""
        # Use unique source name to avoid conflicts
        with Session(engine) as session:
            config = SourceConfig(name="reconcile_test_nasa", enabled=True)
            session.add(config)
            session.commit()
        
        mock_plugin.return_value = 5
        
        results = reconcile()
        
        assert "reconcile_test_nasa" in results
        assert results["reconcile_test_nasa"] == 5

    @patch('app.services.reconcile._reconcile_plugin')
    def test_reconcile_updates_last_fetched(self, mock_plugin):
        """Test that reconcile updates last_fetched_at timestamp."""
        from datetime import datetime
        
        # Use unique source name
        with Session(engine) as session:
            config = SourceConfig(name="reconcile_test_fetch", enabled=True)
            session.add(config)
            session.commit()
            
            assert config.last_fetched_at is None
        
        mock_plugin.return_value = 0
        
        reconcile()
        
        # Verify timestamp was updated
        with Session(engine) as session:
            config = session.execute(
                select(SourceConfig).where(SourceConfig.name == "reconcile_test_fetch")
            ).scalars().first()
            assert config.last_fetched_at is not None

    @patch('app.services.reconcile._reconcile_plugin')
    def test_reconcile_returns_counts(self, mock_plugin):
        """Test that reconcile returns correct counts."""
        # Use unique source name
        with Session(engine) as session:
            config = SourceConfig(name="reconcile_test_count", enabled=True)
            session.add(config)
            session.commit()
        
        mock_plugin.return_value = 3
        
        results = reconcile()
        
        assert isinstance(results, dict)
        assert "reconcile_test_count" in results
        assert results["reconcile_test_count"] == 3

    @patch('app.services.reconcile._reconcile_plugin')
    def test_reconcile_no_enabled_sources(self, mock_plugin):
        """Test reconcile when no sources are enabled."""
        # Disable all existing sources
        with Session(engine) as session:
            configs = session.execute(select(SourceConfig)).scalars().all()
            for config in configs:
                config.enabled = False
            session.commit()
        
        results = reconcile()
        
        assert len(results) == 0
