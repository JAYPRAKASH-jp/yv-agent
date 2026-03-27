import json
import logging
import time
from pathlib import Path

from googleapiclient.http import MediaFileUpload
from googleapiclient.errors import HttpError

from chunk5_upload.models import UploadResult

logger = logging.getLogger(__name__)

RETRIABLE_STATUS_CODES = [500, 502, 503, 504]
MAX_RETRIES = 3
RETRY_DELAY_SECONDS = 5


class YouTubeUploader:

    def __init__(self, service):
        self.service = service

    def upload(self, video_path, metadata, thumbnail_path=None):
        video_path = Path(video_path)
        if not video_path.exists():
            raise FileNotFoundError(f"Video file not found: {video_path}")

        file_size_mb = round(video_path.stat().st_size / (1024 * 1024), 2)
        logger.info(
            "Starting upload | file=%s | size=%.2f MB | title='%s' | privacy=%s",
            video_path.name, file_size_mb,
            metadata.title, metadata.privacy_status,
        )

        body = {
            "snippet": {
                "title": metadata.title,
                "description": metadata.description,
                "tags": metadata.tags,
                "categoryId": metadata.category_id,
                "defaultLanguage": metadata.language,
                "defaultAudioLanguage": metadata.language,
            },
            "status": {
                "privacyStatus": metadata.privacy_status,
                "selfDeclaredMadeForKids": metadata.made_for_kids,
            },
        }

        if metadata.is_short:
            body["snippet"]["title"] = metadata.title

        media = MediaFileUpload(
            str(video_path),
            mimetype="video/mp4",
            resumable=True,
            chunksize=1024 * 1024 * 5,  # 5MB chunks
        )

        request = self.service.videos().insert(
            part="snippet,status",
            body=body,
            media_body=media,
        )

        response = self._execute_upload(request)

        video_id = response["id"]
        channel_id = response["snippet"].get("channelId", "")
        video_url = f"https://www.youtube.com/watch?v={video_id}"

        logger.info(
            "Video uploaded | id=%s | url=%s | channel=%s",
            video_id, video_url, channel_id,
        )

        # Set thumbnail
        thumbnail_set = False
        if thumbnail_path:
            thumbnail_set = self._set_thumbnail(video_id, thumbnail_path)

        result = UploadResult(
            video_id=video_id,
            video_url=video_url,
            channel_id=channel_id,
            title=metadata.title,
            privacy_status=metadata.privacy_status,
            thumbnail_set=thumbnail_set,
            upload_status="uploaded",
        )

        return result

    def _execute_upload(self, request):
        response = None
        retry_count = 0

        while response is None:
            try:
                logger.info("Uploading video chunk...")
                status, response = request.next_chunk()

                if status:
                    progress = int(status.progress() * 100)
                    logger.info("Upload progress: %d%%", progress)

            except HttpError as exc:
                if exc.resp.status in RETRIABLE_STATUS_CODES:
                    retry_count += 1
                    if retry_count > MAX_RETRIES:
                        logger.error(
                            "Upload failed after %d retries | status=%s",
                            MAX_RETRIES, exc.resp.status,
                        )
                        raise

                    logger.warning(
                        "Retriable error %d, retrying in %ds (attempt %d/%d)",
                        exc.resp.status, RETRY_DELAY_SECONDS,
                        retry_count, MAX_RETRIES,
                    )
                    time.sleep(RETRY_DELAY_SECONDS)
                else:
                    logger.error(
                        "Non-retriable upload error | status=%s | detail=%s",
                        exc.resp.status, exc.content[:300],
                    )
                    raise

            except Exception as exc:
                retry_count += 1
                if retry_count > MAX_RETRIES:
                    logger.error("Upload failed after %d retries: %s", MAX_RETRIES, exc)
                    raise

                logger.warning(
                    "Upload error, retrying in %ds (attempt %d/%d): %s",
                    RETRY_DELAY_SECONDS, retry_count, MAX_RETRIES, exc,
                )
                time.sleep(RETRY_DELAY_SECONDS)

        logger.info("Upload complete | response_id=%s", response.get("id"))
        return response

    def _set_thumbnail(self, video_id, thumbnail_path):
        thumbnail_path = Path(thumbnail_path)

        if not thumbnail_path.exists():
            logger.warning(
                "Thumbnail file not found, skipping | path=%s",
                thumbnail_path,
            )
            return False

        try:
            logger.info(
                "Setting thumbnail | video=%s | file=%s",
                video_id, thumbnail_path.name,
            )

            media = MediaFileUpload(
                str(thumbnail_path),
                mimetype="image/png",
            )

            self.service.thumbnails().set(
                videoId=video_id,
                media_body=media,
            ).execute()

            logger.info("Thumbnail set successfully | video=%s", video_id)
            return True

        except HttpError as exc:
            if "forbidden" in str(exc).lower() or exc.resp.status == 403:
                logger.warning(
                    "Cannot set custom thumbnail. "
                    "Your channel may not be verified. "
                    "Verify at: https://www.youtube.com/verify | error=%s",
                    exc,
                )
            else:
                logger.warning(
                    "Thumbnail upload failed | video=%s | error=%s",
                    video_id, exc,
                )
            return False

        except Exception as exc:
            logger.warning(
                "Thumbnail upload failed | video=%s | error=%s",
                video_id, exc,
            )
            return False

    def get_video_status(self, video_id):
        try:
            request = self.service.videos().list(
                part="status,snippet,statistics",
                id=video_id,
            )
            response = request.execute()

            if not response.get("items"):
                logger.warning("Video not found | id=%s", video_id)
                return None

            video = response["items"][0]
            status = video["status"]
            snippet = video["snippet"]

            info = {
                "video_id": video_id,
                "title": snippet.get("title"),
                "privacy": status.get("privacyStatus"),
                "upload_status": status.get("uploadStatus"),
                "publish_at": status.get("publishAt"),
            }

            logger.info(
                "Video status | id=%s | privacy=%s | upload_status=%s",
                video_id, info["privacy"], info["upload_status"],
            )

            return info

        except Exception as exc:
            logger.error("Failed to get video status: %s", exc)
            return None