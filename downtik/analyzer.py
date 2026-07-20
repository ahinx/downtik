import csv
from pathlib import Path
from datetime import datetime
from collections import Counter, defaultdict


def calculate_viral_score(video: dict) -> float:
    view = video.get("view_count", 0) or 0
    like = video.get("like_count", 0) or 0
    comment = video.get("comment_count", 0) or 0
    share = video.get("share_count", 0) or 0
    save = video.get("save_count", 0) or 0

    like_rate = like / max(view, 1)
    comment_rate = comment / max(view, 1)
    share_rate = share / max(view, 1)
    save_rate = save / max(view, 1)

    score = (
        min(view / 10000, 1) * 0.1
        + min(like_rate * 20, 1) * 0.15
        + min(save_rate * 50, 1) * 0.25
        + min(share_rate * 100, 1) * 0.35
        + min(comment_rate * 200, 1) * 0.15
    ) * 100

    return round(score, 2)


DAY_NAMES = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]


def _get_day(date_str: str) -> str:
    if len(date_str) >= 8:
        try:
            return DAY_NAMES[datetime.strptime(date_str, "%Y%m%d").weekday()]
        except ValueError:
            pass
    return ""


class Analyzer:
    def __init__(self, output_dir: Path):
        self.output_dir = output_dir
        self.reports_dir = output_dir / "reports"

    def analyze(
        self,
        all_metadata: dict[str, list[dict]],
        growth_diffs: dict[str, list[dict]] | None = None,
    ):
        self.reports_dir.mkdir(parents=True, exist_ok=True)

        videos_flat = []
        for username, videos in all_metadata.items():
            for v in videos:
                v["_username"] = username
                v["_viral_score"] = calculate_viral_score(v)
                videos_flat.append(v)

        videos_flat.sort(key=lambda x: x["_viral_score"], reverse=True)
        self._export_full_analysis(videos_flat, growth_diffs)

    def _export_full_analysis(
        self, videos: list[dict], growth_diffs: dict[str, list[dict]] | None
    ):
        path = self.reports_dir / "full_analysis.csv"

        tag_counter = Counter()
        sound_counter = Counter()
        day_counter: dict[str, dict] = defaultdict(
            lambda: {"count": 0, "total_views": 0, "total_score": 0.0}
        )
        duration_brackets = [(0, 15), (15, 30), (30, 60), (60, 120), (120, 300)]
        dur_counter: dict[str, dict] = defaultdict(
            lambda: {"count": 0, "total_views": 0, "total_score": 0.0}
        )

        for v in videos:
            tags = v.get("tags", [])
            if isinstance(tags, str):
                tags = [tags]
            for tag in tags:
                tag = tag.lstrip("#")
                if tag:
                    tag_counter[tag] += 1

            sound = v.get("sound", {})
            if isinstance(sound, dict):
                sname = sound.get("name", "")
            else:
                sname = str(sound) if sound else ""
            if sname:
                sound_counter[sname] += 1

            day = _get_day(v.get("upload_date", ""))
            if day:
                day_counter[day]["count"] += 1
                day_counter[day]["total_views"] += v.get("view_count", 0) or 0
                day_counter[day]["total_score"] += v.get("_viral_score", 0) or 0

            dur = v.get("duration", 0) or 0
            for lo, hi in duration_brackets:
                if lo <= dur < hi:
                    label = f"{lo}-{hi}s"
                    dur_counter[label]["count"] += 1
                    dur_counter[label]["total_views"] += v.get("view_count", 0) or 0
                    dur_counter[label]["total_score"] += v.get("_viral_score", 0) or 0
                    break

        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)

            writer.writerow(["========== METADATA VIDEO =========="])
            writer.writerow(
                [
                    "rank",
                    "username",
                    "video_id",
                    "title",
                    "duration",
                    "upload_date",
                    "posting_day",
                    "view_count",
                    "like_count",
                    "comment_count",
                    "share_count",
                    "save_count",
                    "like_rate",
                    "save_rate",
                    "share_rate",
                    "viral_score",
                    "tags",
                    "sound_name",
                    "webpage_url",
                ]
            )
            for rank, v in enumerate(videos, 1):
                view = v.get("view_count", 0) or 0
                like = v.get("like_count", 0) or 0
                save = v.get("save_count", 0) or 0
                share = v.get("share_count", 0) or 0
                comment = v.get("comment_count", 0) or 0
                tags_raw = v.get("tags", [])
                tags_str = (
                    "|".join(
                        t if isinstance(t, str) else t.get("name", "") for t in tags_raw
                    )
                    if isinstance(tags_raw, list)
                    else str(tags_raw)
                )
                sound = v.get("sound", {})
                sound_name = (
                    sound.get("name", "") if isinstance(sound, dict) else str(sound)
                )
                writer.writerow(
                    [
                        rank,
                        v.get("_username", ""),
                        v.get("id", ""),
                        v.get("title", ""),
                        v.get("duration", 0),
                        v.get("upload_date", ""),
                        _get_day(v.get("upload_date", "")),
                        view,
                        like,
                        comment,
                        share,
                        save,
                        round(like / max(view, 1), 4),
                        round(save / max(view, 1), 4),
                        round(share / max(view, 1), 4),
                        v.get("_viral_score", 0),
                        tags_str,
                        sound_name,
                        v.get("webpage_url", ""),
                    ]
                )

            writer.writerow([])
            writer.writerow(["========== TRENDING SOUNDS =========="])
            writer.writerow(["sound_name", "usage_count"])
            for name, count in sound_counter.most_common(100):
                writer.writerow([name, count])

            writer.writerow([])
            writer.writerow(["========== HASHTAG ANALYSIS =========="])
            writer.writerow(["hashtag", "frequency", "viral_percentage"])
            total_videos = len(videos)
            for tag, count in tag_counter.most_common(100):
                writer.writerow(
                    [f"#{tag}", count, round(count / max(total_videos, 1) * 100, 1)]
                )

            writer.writerow([])
            writer.writerow(["========== POSTING PATTERN =========="])
            writer.writerow(
                ["day", "video_count", "total_views", "avg_views", "avg_viral_score"]
            )
            for day_name in DAY_NAMES:
                d = day_counter[day_name]
                writer.writerow(
                    [
                        day_name,
                        d["count"],
                        d["total_views"],
                        d["total_views"] // max(d["count"], 1),
                        round(d["total_score"] / max(d["count"], 1), 2),
                    ]
                )

            writer.writerow([])
            writer.writerow(["========== OPTIMAL DURATION =========="])
            writer.writerow(
                [
                    "duration_range",
                    "video_count",
                    "total_views",
                    "avg_views",
                    "avg_viral_score",
                ]
            )
            for label in sorted(dur_counter.keys()):
                d = dur_counter[label]
                writer.writerow(
                    [
                        label,
                        d["count"],
                        d["total_views"],
                        d["total_views"] // max(d["count"], 1),
                        round(d["total_score"] / max(d["count"], 1), 2),
                    ]
                )

            if growth_diffs:
                writer.writerow([])
                writer.writerow(["========== GROWTH TRACKER =========="])
                writer.writerow(
                    [
                        "username",
                        "video_id",
                        "title",
                        "view_growth",
                        "like_growth",
                        "share_growth",
                        "save_growth",
                    ]
                )
                for username, diffs in growth_diffs.items():
                    for d in diffs:
                        writer.writerow(
                            [
                                username,
                                d.get("id", ""),
                                d.get("title", ""),
                                d.get("view_growth", 0),
                                d.get("like_growth", 0),
                                d.get("share_growth", 0),
                                d.get("save_growth", 0),
                            ]
                        )
