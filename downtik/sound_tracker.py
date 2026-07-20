import re
import json
import random
import asyncio
from pathlib import Path
from .downloader import Downloader
from .errors import DowntikError, SoundNotFoundError


class SoundTracker:
    def __init__(
        self,
        sound_id: str,
        output_dir: str = "./downloads",
        delay_min: int = 2,
        delay_max: int = 5,
        max_videos: int = 100,
        on_progress: callable = None,
    ):
        self.sound_id = sound_id
        self.output_dir = Path(output_dir).resolve()
        self.sound_dir = self.output_dir / "_sound_tracks" / sound_id
        self.delay_min = delay_min
        self.delay_max = delay_max
        self.max_videos = max_videos
        self.on_progress = on_progress
        self.stats = {"downloaded": 0, "failed": 0, "skipped": 0}
        self._downloader = Downloader(
            output_dir=str(self.sound_dir),
            delay_min=delay_min,
            delay_max=delay_max,
            max_videos=max_videos,
            on_progress=on_progress,
        )

    async def _search_by_sound(self) -> list[dict]:
        url = f"https://www.tiktok.com/music/{self.sound_id}"
        videos = self._downloader.fetch_video_list(f"music/{self.sound_id}")

        if not videos:
            raise SoundNotFoundError(self.sound_id)

        return videos

    async def run(self) -> dict:
        if self.on_progress:
            self.on_progress("sound_search", {"sound_id": self.sound_id})

        videos = await self._search_by_sound()

        if not videos:
            return {"sound_id": self.sound_id, "total": 0, "downloaded": 0}

        total = len(videos)
        downloaded = 0
        failed = 0
        skipped = 0

        for i, video in enumerate(videos, 1):
            username = video.get("uploader", video.get("_username", "unknown"))
            if self.on_progress:
                self.on_progress(
                    "sound_downloading",
                    {
                        "sound_id": self.sound_id,
                        "video": video,
                        "current": i,
                        "total": total,
                    },
                )

            try:
                success = self._downloader.download_video(username, video)
                if success:
                    downloaded += 1
                else:
                    skipped += 1
            except DowntikError:
                failed += 1
                if self.on_progress:
                    self.on_progress(
                        "sound_error",
                        {
                            "sound_id": self.sound_id,
                            "video": video,
                        },
                    )

            if i < total:
                await asyncio.sleep(random.uniform(self.delay_min, self.delay_max))

        if self.on_progress:
            self.on_progress(
                "sound_done",
                {
                    "sound_id": self.sound_id,
                    "total": total,
                    "downloaded": downloaded,
                    "failed": failed,
                    "skipped": skipped,
                },
            )

        return {
            "sound_id": self.sound_id,
            "total": total,
            "downloaded": downloaded,
            "failed": failed,
            "skipped": skipped,
        }
