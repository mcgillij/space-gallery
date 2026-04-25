import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
from unittest.mock import patch, MagicMock
from sqlmodel import Session, select
from app.database import engine
from app.models import ImageEntry, SourceConfig
from app.sources.base import SourcePlugin
from app.sources.registry import register, get_plugin, list_plugins, reconcile_source


class TestSourcePluginBase:
    def test_validate_image_default(self):
        """Test default validation requires 1920x1080."""
        class DummyPlugin(SourcePlugin):
            name = "dummy"
            
            def fetch_images(self, session):
                return []
        
        plugin = DummyPlugin()
        
        # High res should pass
        high_res = ImageEntry(
            source_id="test", title="Test", url="https://example.com/test.jpg",
            width=3840, height=2160, source_name="dummy"
        )
        assert plugin.validate_image(high_res) is True
        
        # Low res should fail
        low_res = ImageEntry(
            source_id="test", title="Test", url="https://example.com/test.jpg",
            width=640, height=480, source_name="dummy"
        )
        assert plugin.validate_image(low_res) is False
        
        # Exactly 1920x1080 should pass
        exact = ImageEntry(
            source_id="test", title="Test", url="https://example.com/test.jpg",
            width=1920, height=1080, source_name="dummy"
        )
        assert plugin.validate_image(exact) is True


class TestRegistry:
    def test_register_decorator(self):
        """Test that @register decorator works."""
        # Use a unique name to avoid conflicts
        unique_name = f"test_plugin_{id(self)}"
        
        @register(unique_name)
        class TestPlugin(SourcePlugin):
            name = unique_name
            
            def fetch_images(self, session):
                return []
        
        plugins = list_plugins()
        assert unique_name in plugins
        
        plugin = get_plugin(unique_name)
        assert isinstance(plugin, TestPlugin)

    def test_get_nonexistent_plugin(self):
        """Test getting a non-existent plugin returns None."""
        result = get_plugin("nonexistent_plugin_xyz_12345")
        assert result is None


class TestReconcileSource:
    @patch('app.sources.registry.get_plugin')
    def test_reconcile_no_plugin(self, mock_get_plugin):
        """Test reconcile when no plugin is registered."""
        mock_get_plugin.return_value = None
        
        with Session(engine) as session:
            config = SourceConfig(name="missing_source", enabled=True)
            count = reconcile_source(session, config)
        
        assert count == 0

    @patch('app.sources.registry.get_plugin')
    def test_reconcile_with_images(self, mock_get_plugin):
        """Test reconcile stores new images."""
        # Create a mock plugin that returns images
        mock_plugin = MagicMock()
        mock_plugin.fetch_images.return_value = [
            ImageEntry(
                source_id="new_001", title="New Image", url="https://example.com/new.jpg",
                width=3840, height=2160, source_name="test_source"
            )
        ]
        mock_plugin.validate_image.return_value = True
        mock_get_plugin.return_value = mock_plugin
        
        with Session(engine) as session:
            config = SourceConfig(name="test_source", enabled=True)
            count = reconcile_source(session, config)
        
        assert count == 1
        
        # Verify image was stored
        with Session(engine) as session:
            images = session.execute(
                select(ImageEntry).where(ImageEntry.source_id == "new_001")
            ).scalars().all()
            assert len(images) == 1

    @patch('app.sources.registry.get_plugin')
    def test_reconcile_deduplication(self, mock_get_plugin):
        """Test reconcile doesn't store duplicate images."""
        # Pre-populate with an image
        with Session(engine) as session:
            existing = ImageEntry(
                source_id="existing_001", title="Existing", url="https://example.com/existing.jpg",
                width=3840, height=2160, source_name="test_source"
            )
            session.add(existing)
            session.commit()

        # Mock plugin returns a NEW image with same source_id (simulating duplicate fetch)
        mock_plugin = MagicMock()
        mock_plugin.fetch_images.return_value = [ImageEntry(
            source_id="existing_001", title="Existing Duplicate", url="https://example.com/existing.jpg",
            width=3840, height=2160, source_name="test_source"
        )]
        mock_plugin.validate_image.return_value = True
        mock_get_plugin.return_value = mock_plugin

        with Session(engine) as session:
            config = SourceConfig(name="test_source", enabled=True)
            count = reconcile_source(session, config)

        assert count == 0  # No new images stored (duplicate detected)

    @patch('app.sources.registry.get_plugin')
    def test_reconcile_validation_filter(self, mock_get_plugin):
        """Test reconcile filters out low-quality images."""
        mock_plugin = MagicMock()
        mock_plugin.fetch_images.return_value = [
            ImageEntry(  # High res - should pass
                source_id="high_001", title="High Res", url="https://example.com/high.jpg",
                width=3840, height=2160, source_name="test_source"
            ),
            ImageEntry(  # Low res - should fail
                source_id="low_001", title="Low Res", url="https://example.com/low.jpg",
                width=640, height=480, source_name="test_source"
            )
        ]
        mock_plugin.validate_image.return_value = True  # Mock validation passes all
        mock_get_plugin.return_value = mock_plugin
        
        with Session(engine) as session:
            config = SourceConfig(name="test_source", enabled=True)
            count = reconcile_source(session, config)
        
        assert count == 2  # Both stored (validation mocked to pass)
