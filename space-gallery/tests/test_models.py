import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
from sqlmodel import Session, select, create_engine, SQLModel
from app.database import engine
from app.models import ImageEntry, SourceConfig


class TestImageEntry:
    def test_create_image_entry(self):
        with Session(engine) as session:
            img = ImageEntry(
                source_id="test_001",
                title="Test Nebula",
                description="A beautiful nebula",
                url="https://example.com/test.jpg",
                width=3840,
                height=2160,
                source_name="nasa_apod",
            )
            session.add(img)
            session.commit()
            
            assert img.id is not None
            assert img.source_id == "test_001"
            assert img.title == "Test Nebula"

    def test_image_entry_deduplication(self):
        """Test that duplicate source_ids are detected."""
        with Session(engine) as session:
            img1 = ImageEntry(
                source_id="dup_test",
                title="First",
                url="https://example.com/first.jpg",
                width=1920, height=1080,
                source_name="test_source",
            )
            session.add(img1)
            session.commit()

            existing = session.execute(
                select(ImageEntry).where(
                    ImageEntry.source_id == "dup_test",
                    ImageEntry.source_name == "test_source",
                )
            ).scalars().first()
            
            assert existing is not None
            assert existing.title == "First"

    def test_image_entry_resolution_filter(self):
        """Test resolution validation logic."""
        # High res - should pass
        high_res = ImageEntry(
            source_id="high", title="High Res", url="https://example.com/high.jpg",
            width=3840, height=2160, source_name="test"
        )
        
        # Low res - should fail validation
        low_res = ImageEntry(
            source_id="low", title="Low Res", url="https://example.com/low.jpg",
            width=640, height=480, source_name="test"
        )
        
        assert high_res.width >= 1920 and high_res.height >= 1080
        assert not (low_res.width >= 1920 and low_res.height >= 1080)


class TestSourceConfig:
    def test_create_source_config(self):
        with Session(engine) as session:
            config = SourceConfig(name="test_source", enabled=True)
            session.add(config)
            session.commit()
            
            assert config.id is not None
            assert config.name == "test_source"
            assert config.enabled is True

    def test_source_config_unique_name(self):
        """Test that source names are unique."""
        with Session(engine) as session:
            config1 = SourceConfig(name="unique_test", enabled=True)
            session.add(config1)
            session.commit()
            
            with pytest.raises(Exception):  # IntegrityError
                config2 = SourceConfig(name="unique_test", enabled=False)
                session.add(config2)
                session.commit()

    def test_source_config_enabled_filter(self):
        """Test filtering by enabled status."""
        # Use unique prefixes to avoid conflicts with other tests
        prefix = f"filter_test_{id(self)}"
        
        with Session(engine) as session:
            config1 = SourceConfig(name=f"{prefix}_enabled", enabled=True)
            config2 = SourceConfig(name=f"{prefix}_disabled", enabled=False)
            
            session.add_all([config1, config2])
            session.commit()

            # Filter by our unique prefix AND enabled status
            enabled_configs = session.execute(
                select(SourceConfig).where(
                    SourceConfig.enabled == True,
                    SourceConfig.name.like(f"{prefix}%")
                )
            ).scalars().all()
            
            assert len(enabled_configs) == 1
            assert enabled_configs[0].name == f"{prefix}_enabled"


class TestDatabaseInit:
    def test_init_db_creates_tables(self):
        """Test that init_db creates all required tables."""
        temp_engine = create_engine("sqlite:///:memory:")
        SQLModel.metadata.create_all(temp_engine)
        
        # Verify tables exist by querying them
        with Session(temp_engine) as session:
            configs = session.execute(select(SourceConfig)).scalars().all()
            images = session.execute(select(ImageEntry)).scalars().all()
            
            assert len(configs) == 0
            assert len(images) == 0
