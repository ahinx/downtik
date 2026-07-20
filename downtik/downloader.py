import os
import re
import json
import random
import subprocess
import asyncio
from pathlib import Path
from typing import Callable, TYPE_CHECKING
from .errors import AccountNotFoundError, NoVideosError, DownloadError

if TYPE_CHECKING:
    from .tracker import Tracker

VIDEO_FORMAT = "bestvideo[height<=?1080]+bestaudio/best[height<=?1080]/best"


class Downloader:
    def __init__(
        self,
        output_dir: str = "./downloads",
        delay_min: int = 2,
        delay_max: int = 5,
        min_views: int = 0,
        max_videos: int = 0,
        dedup: bool = False,
        force: bool = False,
        meta_level: str = "basic",
        max_concurrent: int = 2,
        on_progress: Callable | None = None,
    ):
        self.output_dir = Path(output_dir).resolve()
        self.delay_min = delay_min
        self.delay_max = delay_max
        self.min_views = min_views
        self.max_videos = max_videos
        self.dedup = dedup
        self.force = force
        self.meta_level = meta_level
        self.max_concurrent = max_concurrent
        self.on_progress = on_progress
        self._dedup_ids: set = set()

        self.stats = {
            "success": 0,
            "skipped": 0,
            "failed": 0,
            "filtered": 0,
        }

    def _normalize_username(self, username: str) -> str:
        username = username.strip().lstrip("@")
        return username

    def _get_user_url(self, username: str) -> str:
        return f"https://www.tiktok.com/@{username}"

    def _get_video_url(self, username: str, video_id: str) -> str:
        return f"https://www.tiktok.com/@{username}/video/{video_id}"

    def _get_user_folder(self, username: str) -> Path:
        return self.output_dir / f"@{username}"

    def _sanitize_filename(self, title: str) -> str:
        safe = re.sub(r'[<>:"/\\|?*]', "_", title)
        safe = re.sub(r"\s+", " ", safe).strip()
        return safe[:100]

    def _parse_flat_playlist(self, raw: str) -> list[dict]:
        videos = []
        for line in raw.strip().splitlines():
            if not line.strip():
                continue
            try:
                data = json.loads(line)
            except json.JSONDecodeError:
                continue
            video = {
                "id": data.get("id", ""),
                "title": data.get("title", ""),
                "duration": data.get("duration", 0),
                "view_count": data.get("view_count", 0),
                "upload_date": data.get("upload_date", ""),
                "thumbnail": data.get("thumbnail", ""),
                "webpage_url": data.get("webpage_url", ""),
                "tags": data.get("tags", []),
                "music": data.get("music", ""),
                "sound": {
                    "name": (data.get("music") or ""),
                    "author": "",
                    "id": "",
                },
            }
            videos.append(video)
        return videos

    def fetch_video_list(self, username: str) -> list[dict]:
        normalized = self._normalize_username(username)
        url = self._get_user_url(normalized)

        cmd = [
            "yt-dlp",
            "--flat-playlist",
            "--dump-json",
            "--no-warnings",
            "--ignore-errors",
            "--extractor-retries",
            "3",
            url,
        ]

        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=120,
        )

        if result.returncode != 0:
            stderr = result.stderr.lower()
            if "404" in stderr or "not found" in stderr or "doesn't exist" in stderr:
                raise AccountNotFoundError(normalized)
            raise AccountNotFoundError(normalized)

        videos = self._parse_flat_playlist(result.stdout)

        if not videos:
            raise NoVideosError(normalized)

        return videos

    def fetch_video_metadata(self, username: str, video_id: str) -> dict | None:
        normalized = self._normalize_username(username)
        url = self._get_video_url(normalized, video_id)

        cmd = [
            "yt-dlp",
            "--dump-json",
            "--no-warnings",
            "--ignore-errors",
            url,
        ]

        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            if result.returncode != 0 or not result.stdout.strip():
                return None
            data = json.loads(result.stdout.strip())
            return {
                "id": data.get("id", video_id),
                "title": data.get("title", ""),
                "description": data.get("description", ""),
                "duration": data.get("duration", 0),
                "view_count": data.get("view_count", 0),
                "like_count": data.get("like_count", 0),
                "comment_count": data.get("comment_count", 0),
                "share_count": data.get("share_count", 0),
                "save_count": data.get("save_count", 0),
                "upload_date": data.get("upload_date", ""),
                "tags": data.get("tags", []),
                "music": data.get("music", ""),
                "sound": {
                    "name": data.get("music") or "",
                    "author": data.get("artist", ""),
                    "id": data.get("sound_id", ""),
                },
                "thumbnail": data.get("thumbnail", ""),
                "webpage_url": data.get("webpage_url", url),
                "width": data.get("width", 0),
                "height": data.get("height", 0),
                "format": data.get("ext", "mp4"),
            }
        except (
            subprocess.TimeoutExpired,
            json.JSONDecodeError,
            subprocess.CalledProcessError,
        ):
            return None

    def download_video(self, username: str, video: dict) -> bool:
        normalized = self._normalize_username(username)
        video_id = video["id"]
        video_title = video.get("title", video_id)
        safe_title = self._sanitize_filename(video_title)
        folder = self._get_user_folder(normalized)
        folder.mkdir(parents=True, exist_ok=True)

        filename = f"video_{video_id}_{safe_title}.mp4"
        filepath = folder / filename

        if filepath.exists() and not self.force:
            self.stats["skipped"] += 1
            return False

        url = self._get_video_url(normalized, video_id)

        cmd = [
            "yt-dlp",
            "-f",
            VIDEO_FORMAT,
            "-o",
            str(filepath),
            "--no-warnings",
            "--ignore-errors",
            "--no-overwrites" if not self.force else "--yes-overwrites",
            "--no-post-overwrites",
            "--extractor-retries",
            "3",
            "--retries",
            "5",
            "--fragment-retries",
            "5",
            url,
        ]

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300,
            )
            if result.returncode != 0:
                if filepath.exists() and filepath.stat().st_size > 0:
                    self.stats["success"] += 1
                    return True
                raise DownloadError(video_id, normalized, result.stderr[:200])

            if filepath.exists() and filepath.stat().st_size > 0:
                self.stats["success"] += 1
                return True
            else:
                raise DownloadError(
                    video_id, normalized, "File kosong setelah download"
                )

        except subprocess.TimeoutExpired:
            if filepath.exists() and filepath.stat().st_size > 0:
                self.stats["success"] += 1
                return True
            raise DownloadError(video_id, normalized, "Timeout")

    def _apply_filters(self, videos: list[dict]) -> list[dict]:
        filtered = []
        for v in videos:
            if self.min_views > 0 and (v.get("view_count", 0) or 0) < self.min_views:
                self.stats["filtered"] += 1
                if self.on_progress:
                    self.on_progress("filtered", v)
                continue
            if self.dedup and v["id"] in self._dedup_ids:
                self.stats["filtered"] += 1
                if self.on_progress:
                    self.on_progress("dedup", v)
                continue
            self._dedup_ids.add(v["id"])
            filtered.append(v)

        if self.max_videos > 0:
            filtered = filtered[: self.max_videos]

        return filtered

    async def process_account(
        self, username: str, tracker: "Tracker | None" = None
    ) -> dict:
        normalized = self._normalize_username(username)

        if self.on_progress:
            self.on_progress("fetching", {"username": normalized})

        videos = self.fetch_video_list(normalized)

        existing_ids = set()
        if tracker:
            existing_ids = tracker.get_downloaded_ids(normalized)

        videos = self._apply_filters(videos)

        if not videos:
            if self.on_progress:
                self.on_progress("no_videos", {"username": normalized})
            return {
                "username": normalized,
                "total": 0,
                "downloaded": 0,
                "skipped": 0,
                "failed": 0,
            }

        downloaded = 0
        skipped = 0
        failed = 0
        total = len(videos)

        for i, video in enumerate(videos, 1):
            if video["id"] in existing_ids and not self.force:
                skipped += 1
                if self.on_progress:
                    self.on_progress(
                        "skip",
                        {
                            "username": normalized,
                            "video": video,
                            "current": i,
                            "total": total,
                        },
                    )
                continue

            if self.on_progress:
                self.on_progress(
                    "downloading",
                    {
                        "username": normalized,
                        "video": video,
                        "current": i,
                        "total": total,
                    },
                )

            try:
                success = self.download_video(normalized, video)
                if success:
                    downloaded += 1
                    if tracker:
                        tracker.mark_downloaded(normalized, video["id"])
                else:
                    skipped += 1
            except DownloadError as e:
                failed += 1
                if self.on_progress:
                    self.on_progress(
                        "error",
                        {"username": normalized, "video": video, "error": str(e)},
                    )

            if i < total:
                delay = random.uniform(self.delay_min, self.delay_max)
                await asyncio.sleep(delay)

        if tracker:
            tracker.save(normalized)

        if self.on_progress:
            self.on_progress(
                "done",
                {
                    "username": normalized,
                    "total": total,
                    "downloaded": downloaded,
                    "skipped": skipped + self.stats.get("filtered", 0),
                    "failed": failed,
                },
            )

        return {
            "username": normalized,
            "total": total,
            "downloaded": downloaded,
            "skipped": skipped,
            "failed": failed,
        }

    async def process_accounts(
        self, usernames: list[str], tracker: "Tracker | None" = None
    ) -> list[dict]:
        semaphore = asyncio.Semaphore(self.max_concurrent)

        async def _process(username: str):
            async with semaphore:
                return await self.process_account(username, tracker)

        tasks = [_process(u) for u in usernames]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        final = []
        for r in results:
            if isinstance(r, Exception):
                final.append({"error": str(r)})
            else:
                final.append(r)
        return final
