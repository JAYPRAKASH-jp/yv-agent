from typing import List
from pydantic import BaseModel, Field


class WordTimestamp(BaseModel):
    word: str
    offset_ms: float
    duration_ms: float


class AudioSegmentInfo(BaseModel):
    index: int
    speaker: str
    gender: str
    text: str
    emotion: str
    clip_path: str
    clip_duration_ms: float
    start_ms: float = 0.0
    end_ms: float = 0.0
    word_timestamps: List[WordTimestamp] = Field(default_factory=list)


class AudioResult(BaseModel):
    merged_path: str
    total_duration_ms: float
    total_duration_display: str
    session_dir: str
    segments: List[AudioSegmentInfo]