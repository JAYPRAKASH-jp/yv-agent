from pydantic import BaseModel


class VideoResult(BaseModel):
    video_path: str
    thumbnail_path: str
    background_path: str
    ass_path: str
    duration_display: str
    resolution: str
    file_size_mb: float
    video_type: str