import json
import shutil
from pathlib import Path
from datetime import datetime
from typing import Any


class Tracker:
    def __init__(self, output_dir: Path):
        self.output_dir = output_dir
        self._cache: dict[str, dict] = {}
        self._growth_dir = output_dir / "_growth"

    def _get_tracker_path(self, username: str) -> Path:
        return self.output_dir / username / "_downloaded.json"

    def _get_growth_snapshot_path(self, username: str) -> Path:
        folder = self._growth_dir / username
        folder.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y-%m-%dT%H-%M-%S")
        return folder / f"{timestamp}_snapshot.json"

    def get_downloaded_ids(self, username: str) -> set[str]:
        path = self._get_tracker_path(username)
        if not path.exists():
            return set()
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            ids = data.get("downloaded_ids", [])
            self._cache[username] = data
            return set(ids)
        except (json.JSONDecodeError, FileNotFoundError):
            return set()

    def mark_downloaded(self, username: str, video_id: str):
        if username not in self._cache:
            self._cache[username] = {
                "downloaded_ids": [],
                "downloaded_at": datetime.now().isoformat(),
            }
        ids = self._cache[username]["downloaded_ids"]
        if video_id not in ids:
            ids.append(video_id)
        self._cache[username]["downloaded_at"] = datetime.now().isoformat()

    def save(self, username: str):
        path = self._get_tracker_path(username)
        path.parent.mkdir(parents=True, exist_ok=True)
        data = self._cache.get(
            username,
            {"downloaded_ids": [], "downloaded_at": datetime.now().isoformat()},
        )
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def save_growth_snapshot(self, username: str, metadata_list: list[dict]):
        path = self._get_growth_snapshot_path(username)
        path.write_text(json.dumps(metadata_list, indent=2), encoding="utf-8")

    def get_growth_diff(self, username: str) -> list[dict]:
        folder = self._growth_dir / username
        if not folder.exists():
            return []

        snapshots = sorted(folder.glob("*_snapshot.json"))
        if len(snapshots) < 2:
            return []

        try:
            old = json.loads(snapshots[-2].read_text(encoding="utf-8"))
            new = json.loads(snapshots[-1].read_text(encoding="utf-8"))
        except (json.JSONDecodeError, IndexError):
            return []

        old_map = {v["id"]: v for v in old}
        diffs = []
        for v in new:
            old_v = old_map.get(v["id"])
            if old_v:
                diff = {
                    "id": v["id"],
                    "title": v.get("title", ""),
                    "view_growth": (v.get("view_count", 0) or 0)
                    - (old_v.get("view_count", 0) or 0),
                    "like_growth": (v.get("like_count", 0) or 0)
                    - (old_v.get("like_count", 0) or 0),
                    "comment_growth": (v.get("comment_count", 0) or 0)
                    - (old_v.get("comment_count", 0) or 0),
                    "share_growth": (v.get("share_count", 0) or 0)
                    - (old_v.get("share_count", 0) or 0),
                    "save_growth": (v.get("save_count", 0) or 0)
                    - (old_v.get("save_count", 0) or 0),
                }
                diffs.append(diff)
        return diffs
