from typing import Optional
from pydantic import BaseModel


class UploadMetadata(BaseModel):
    title: str
    description: str
    tags: list
    category_id: str
    privacy_status: str
    language: str
    is_short: bool
    made_for_kids: bool = False


class UploadResult(BaseModel):
    video_id: str
    video_url: str
    channel_id: str
    title: str
    privacy_status: str
    thumbnail_set: bool
    upload_status: str