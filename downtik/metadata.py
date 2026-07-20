import json
import csv
import io
from pathlib import Path
from datetime import datetime
from typing import Any


def export_metadata_json(metadata_list: list[dict], filepath: Path):
    filepath.parent.mkdir(parents=True, exist_ok=True)
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(metadata_list, f, indent=2, ensure_ascii=False)


def export_metadata_csv(metadata_list: list[dict], filepath: Path):
    filepath.parent.mkdir(parents=True, exist_ok=True)
    if not metadata_list:
        filepath.write_text("", encoding="utf-8")
        return

    fieldnames = [
        "id",
        "title",
        "duration",
        "view_count",
        "like_count",
        "comment_count",
        "share_count",
        "save_count",
        "upload_date",
        "tags",
        "music",
        "sound_name",
        "sound_author",
        "sound_id",
        "webpage_url",
        "filename",
    ]

    with open(filepath, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for item in metadata_list:
            row = {
                "id": item.get("id", ""),
                "title": item.get("title", ""),
                "duration": item.get("duration", 0),
                "view_count": item.get("view_count", 0),
                "like_count": item.get("like_count", 0),
                "comment_count": item.get("comment_count", 0),
                "share_count": item.get("share_count", 0),
                "save_count": item.get("save_count", 0),
                "upload_date": item.get("upload_date", ""),
                "tags": "|".join(item.get("tags", [])),
                "music": item.get("music", ""),
                "sound_name": item.get("sound", {}).get("name", ""),
                "sound_author": item.get("sound", {}).get("author", ""),
                "sound_id": item.get("sound", {}).get("id", ""),
                "webpage_url": item.get("webpage_url", ""),
                "filename": item.get("filename", ""),
            }
            writer.writerow(row)


def get_metadata_filename(meta_level: str, ext: str = "json") -> str:
    if meta_level == "full":
        return f"metadata_full.{ext}"
    elif meta_level == "adv":
        return f"metadata_adv.{ext}"
    else:
        return f"metadata.{ext}"


def build_metadata_from_video(video: dict, filename: str = "") -> dict:
    return {
        "id": video.get("id", ""),
        "title": video.get("title", ""),
        "filename": filename,
        "duration": video.get("duration", 0),
        "view_count": video.get("view_count", 0),
        "like_count": video.get("like_count", 0),
        "comment_count": video.get("comment_count", 0),
        "share_count": video.get("share_count", 0),
        "save_count": video.get("save_count", 0),
        "upload_date": video.get("upload_date", ""),
        "tags": video.get("tags", []),
        "music": video.get("music", ""),
        "sound": video.get("sound", {}),
        "webpage_url": video.get("webpage_url", ""),
        "description": video.get("description", ""),
        "width": video.get("width", 0),
        "height": video.get("height", 0),
        "format": video.get("format", "mp4"),
    }


def merge_basic_with_full(basic_list: list[dict], full_list: list[dict]) -> list[dict]:
    full_map = {v["id"]: v for v in full_list}
    merged = []
    for b in basic_list:
        f = full_map.get(b["id"], {})
        merged.append(
            {
                **b,
                **{
                    k: f.get(k)
                    for k in (
                        "like_count",
                        "comment_count",
                        "share_count",
                        "save_count",
                        "description",
                        "width",
                        "height",
                        "format",
                    )
                    if k in f
                },
            }
        )
    return merged
