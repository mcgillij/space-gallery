import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient
from sqlmodel import Session, select
from app.main import app
from app.database import engine
from app.models import ImageEntry, SourceConfig


@pytest.fixture
def client():
    """Create a test client."""
    return TestClient(app)


def seed_gallery_data():
    """Helper to seed gallery test data."""
    with Session(engine) as session:
        # Clear existing data first
        for img in session.execute(select(ImageEntry)).scalars().all():
            session.delete(img)
        for config in session.execute(select(SourceConfig)).scalars().all():
            session.delete(config)
        session.commit()  # Commit deletions before inserting new data
        
        # Seed sources
        config1 = SourceConfig(name="nasa_apod", enabled=True)
        config2 = SourceConfig(name="unsplash", enabled=False)
        session.add_all([config1, config2])
        
        # Add test images
        for i in range(5):
            img = ImageEntry(
                source_id=f"gallery_test_{i:03d}",
                title=f"Test Nebula {i}",
                description="A beautiful nebula captured by telescope",
                url=f"https://example.com/nebula{i}.jpg",
                width=3840, height=2160,
                source_name="nasa_apod",
            )
            session.add(img)
        session.commit()


class TestGalleryPage:
    def test_gallery_page_loads(self, client):
        """Test that the gallery page loads successfully."""
        seed_gallery_data()
        response = client.get("/")
        assert response.status_code == 200
        assert "Space Gallery" in response.text

    def test_gallery_shows_images(self, client):
        """Test that images are displayed on the gallery page."""
        seed_gallery_data()
        response = client.get("/")
        
        # Should contain our test image titles
        assert "Test Nebula 0" in response.text
        assert "3840×2160" in response.text

    def test_gallery_pagination(self, client):
        """Test pagination works correctly."""
        seed_gallery_data()
        response = client.get("/?page=1")
        assert response.status_code == 200
        
        # With only 5 images and per_page=20, page 2 should be empty
        response = client.get("/?page=2")
        assert response.status_code == 200


class TestAdminPage:
    def test_admin_page_loads(self, client):
        """Test that the admin page loads successfully."""
        seed_gallery_data()
        response = client.get("/admin")
        assert response.status_code == 200
        assert "Admin — Sources" in response.text

    def test_admin_shows_sources(self, client):
        """Test that sources are displayed on the admin page."""
        seed_gallery_data()
        response = client.get("/admin")
        
        # Should show both seeded sources
        assert "nasa_apod" in response.text
        assert "unsplash" in response.text

    def test_admin_shows_enabled_status(self, client):
        """Test that enabled/disabled status is shown."""
        seed_gallery_data()
        response = client.get("/admin")
        
        # nasa_apod should be enabled (✅), unsplash disabled (⏸️)
        assert "✅" in response.text  # At least one enabled source


class TestReconcileEndpoint:
    @patch('app.routes.admin.reconcile')
    def test_reconcile_trigger(self, mock_reconcile, client):
        """Test that reconcile endpoint triggers the reconcile function."""
        seed_gallery_data()
        mock_reconcile.return_value = {"nasa_apod": 3, "unsplash": 0}
        
        response = client.post("/admin/reconcile")
        assert response.status_code == 200
        
        # Should show results
        assert "nasa_apod" in response.text
        assert "3 new images" in response.text

    @patch('app.routes.admin.reconcile')
    def test_reconcile_error_handling(self, mock_reconcile, client):
        """Test that reconcile errors are handled gracefully."""
        seed_gallery_data()
        mock_reconcile.side_effect = Exception("API timeout")
        
        response = client.post("/admin/reconcile")
        assert response.status_code == 500
        assert "Error" in response.text


class TestRoutes:
    def test_404_handling(self, client):
        """Test that non-existent routes return 404."""
        seed_gallery_data()
        response = client.get("/nonexistent")
        assert response.status_code == 404
