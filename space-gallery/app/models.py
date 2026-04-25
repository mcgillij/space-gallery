from sqlmodel import SQLModel, Field
from typing import Optional
from datetime import datetime


class ImageEntry(SQLModel, table=True):
    __tablename__ = "images"

    id: Optional[int] = Field(default=None, primary_key=True)
    source_id: str = Field(index=True)  # Unique ID from the source API
    title: str
    description: str = ""
    url: str  # Direct image URL
    thumbnail_url: Optional[str] = None
    width: int
    height: int
    source_name: str = Field(index=True)  # e.g., "nasa_apod", "unsplash"
    fetched_at: datetime = Field(default_factory=datetime.utcnow)


class SourceConfig(SQLModel, table=True):
    __tablename__ = "source_configs"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(unique=True, index=True)  # e.g., "nasa_apod", "unsplash"
    enabled: bool = True
    api_key_env_var: str = ""  # env var holding the API key (e.g., "NASA_API_KEY")
    last_fetched_at: Optional[datetime] = None
    config_json: str = "{}"  # JSON string for source-specific settings
