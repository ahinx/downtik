import json
from pathlib import Path
from datetime import datetime
from collections import Counter, defaultdict
from .analyzer import calculate_viral_score


DASHBOARD_TEMPLATE = """<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Downtik Viral Dashboard</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<style>
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #0f0f0f; color: #e0e0e0; padding: 20px; }}
h1 {{ color: #ff0050; margin-bottom: 20px; }}
h2 {{ color: #00f2ea; margin: 30px 0 15px; border-bottom: 1px solid #333; padding-bottom: 8px; }}
.stats-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; margin-bottom: 30px; }}
.stat-card {{ background: #1a1a2e; padding: 20px; border-radius: 12px; border: 1px solid #333; }}
.stat-value {{ font-size: 28px; font-weight: bold; color: #fff; }}
.stat-label {{ font-size: 12px; color: #888; margin-top: 5px; }}
.chart-container {{ background: #1a1a2e; padding: 20px; border-radius: 12px; margin-bottom: 30px; border: 1px solid #333; }}
table {{ width: 100%; border-collapse: collapse; margin: 15px 0 30px; }}
th {{ background: #1a1a2e; color: #00f2ea; padding: 10px; text-align: left; border-bottom: 2px solid #ff0050; }}
td {{ padding: 10px; border-bottom: 1px solid #333; }}
tr:hover td {{ background: #1a1a2e; }}
.score {{ color: #ff0050; font-weight: bold; }}
.positive {{ color: #00f2ea; }}
.container {{ max-width: 1200px; margin: 0 auto; }}
</style>
</head>
<body>
<div class="container">
<h1>Downtik Viral Dashboard</h1>
<p style="color: #888; margin-bottom: 20px;">Generated: {TIMESTAMP}</p>

<div class="stats-grid">
<div class="stat-card"><div class="stat-value">{TOTAL_ACCOUNTS}</div><div class="stat-label">Accounts</div></div>
<div class="stat-card"><div class="stat-value">{TOTAL_VIDEOS}</div><div class="stat-label">Videos</div></div>
<div class="stat-card"><div class="stat-value">{AVG_SCORE}</div><div class="stat-label">Avg Viral Score</div></div>
<div class="stat-card"><div class="stat-value">{TOTAL_VIEWS}</div><div class="stat-label">Total Views</div></div>
</div>

<div class="chart-container">
<h2>Top 10 Videos by Viral Score</h2>
<canvas id="scoreChart" height="100"></canvas>
</div>

<div class="chart-container">
<h2>Sound Popularity</h2>
<canvas id="soundChart" height="80"></canvas>
</div>

<div class="chart-container">
<h2>Hashtag Frequency</h2>
<canvas id="hashtagChart" height="80"></canvas>
</div>

<h2>Top 20 Videos</h2>
<table>
<thead><tr><th>Rank</th><th>Account</th><th>Title</th><th>Score</th><th>Views</th><th>Engagement</th></tr></thead>
<tbody>
{TOP_VIDEOS_ROWS}
</tbody>
</table>

<h2>Growth Summary</h2>
<table>
<thead><tr><th>Account</th><th>View Growth</th><th>Like Growth</th><th>Share Growth</th></tr></thead>
<tbody>
{GROWTH_ROWS}
</tbody>
</table>
</div>

<script>
const scoreCtx = document.getElementById('scoreChart').getContext('2d');
new Chart(scoreCtx, {{
type: 'bar',
data: {{
labels: {SCORE_LABELS},
datasets: [{{
label: 'Viral Score',
data: {SCORE_DATA},
backgroundColor: 'rgba(255, 0, 80, 0.7)',
borderColor: '#ff0050',
borderWidth: 1
}}]
}},
options: {{ indexAxis: 'y', responsive: true, plugins: {{ legend: {{ display: false }} }},
scales: {{ x: {{ beginAtZero: true, grid: {{ color: '#333' }} }}, y: {{ grid: {{ color: '#333' }} }} }} }}
}});

const soundCtx = document.getElementById('soundChart').getContext('2d');
new Chart(soundCtx, {{
type: 'bar',
data: {{
labels: {SOUND_LABELS},
datasets: [{{
label: 'Usage Count',
data: {SOUND_DATA},
backgroundColor: 'rgba(0, 242, 234, 0.7)',
borderColor: '#00f2ea',
borderWidth: 1
}}]
}},
options: {{ indexAxis: 'y', responsive: true, plugins: {{ legend: {{ display: false }} }},
scales: {{ x: {{ beginAtZero: true, grid: {{ color: '#333' }} }}, y: {{ grid: {{ color: '#333' }} }} }} }}
}});

const hashCtx = document.getElementById('hashtagChart').getContext('2d');
new Chart(hashCtx, {{
type: 'bar',
data: {{
labels: {HASHTAG_LABELS},
datasets: [{{
label: 'Frequency',
data: {HASHTAG_DATA},
backgroundColor: 'rgba(255, 215, 0, 0.7)',
borderColor: '#ffd700',
borderWidth: 1
}}]
}},
options: {{ indexAxis: 'y', responsive: true, plugins: {{ legend: {{ display: false }} }},
scales: {{ x: {{ beginAtZero: true, grid: {{ color: '#333' }} }}, y: {{ grid: {{ color: '#333' }} }} }} }}
}});
</script>
</body>
</html>
"""


def generate_dashboard(
    all_metadata: dict[str, list[dict]],
    growth_data: dict[str, list[dict]] | None = None,
    output_path: Path | None = None,
):
    if output_path is None:
        output_path = Path.cwd() / "downloads" / "reports" / "viral_dashboard.html"

    output_path.parent.mkdir(parents=True, exist_ok=True)

    videos_flat = []
    for username, videos in all_metadata.items():
        for v in videos:
            v["_username"] = v.get("_username", username)
            v["_viral_score"] = calculate_viral_score(v)
            videos_flat.append(v)

    videos_flat.sort(key=lambda x: x.get("_viral_score", 0), reverse=True)

    total_accounts = len(all_metadata)
    total_videos = len(videos_flat)
    total_views = sum(v.get("view_count", 0) or 0 for v in videos_flat)
    avg_score = round(
        sum(v.get("_viral_score", 0) for v in videos_flat) / max(total_videos, 1), 1
    )

    top20 = videos_flat[:20]
    top_labels = json.dumps([(v.get("title", "")[:30] + "...") for v in top20])
    top_scores = json.dumps([v.get("_viral_score", 0) for v in top20])

    sound_counts = Counter()
    for v in videos_flat:
        sound = v.get("sound", {})
        if isinstance(sound, dict):
            name = sound.get("name", "")
        else:
            name = str(sound) if sound else ""
        if name:
            sound_counts[name] += 1
    top_sounds = sound_counts.most_common(10)
    sound_labels = json.dumps([s[0][:30] for s in top_sounds])
    sound_data = json.dumps([s[1] for s in top_sounds])

    tag_counter = Counter()
    for v in videos_flat:
        tags = v.get("tags", [])
        if isinstance(tags, str):
            tags = [tags]
        for tag in tags:
            tag = tag.lstrip("#")
            if tag:
                tag_counter[tag] += 1
    top_tags = tag_counter.most_common(15)
    hash_labels = json.dumps(["#" + t[0] for t in top_tags])
    hash_data = json.dumps([t[1] for t in top_tags])

    top_rows = ""
    for i, v in enumerate(top20, 1):
        view = v.get("view_count", 0) or 0
        like = v.get("like_count", 0) or 0
        save = v.get("save_count", 0) or 0
        share = v.get("share_count", 0) or 0
        eng = f"L:{like:,} S:{save:,} Sh:{share:,}"
        top_rows += (
            f"<tr><td>{i}</td><td>@{v.get('_username', '')}</td>"
            f"<td>{v.get('title', '')[:50]}</td>"
            f"<td class='score'>{v.get('_viral_score', 0):.1f}</td>"
            f"<td>{view:,}</td><td>{eng}</td></tr>"
        )

    growth_rows = ""
    if growth_data:
        for username, diffs in growth_data.items():
            total_vg = sum(d.get("view_growth", 0) for d in diffs)
            total_lg = sum(d.get("like_growth", 0) for d in diffs)
            total_sg = sum(d.get("share_growth", 0) for d in diffs)
            cls = "positive" if total_vg > 0 else ""
            growth_rows += (
                f"<tr><td>@{username}</td>"
                f"<td class='{cls}'>+{total_vg:,}</td>"
                f"<td class='{cls}'>+{total_lg:,}</td>"
                f"<td class='{cls}'>+{total_sg:,}</td></tr>"
            )

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    total_views_str = f"{total_views:,}"

    html = DASHBOARD_TEMPLATE.format(
        TIMESTAMP=timestamp,
        TOTAL_ACCOUNTS=total_accounts,
        TOTAL_VIDEOS=total_videos,
        AVG_SCORE=avg_score,
        TOTAL_VIEWS=total_views_str,
        SCORE_LABELS=top_labels,
        SCORE_DATA=top_scores,
        SOUND_LABELS=sound_labels,
        SOUND_DATA=sound_data,
        HASHTAG_LABELS=hash_labels,
        HASHTAG_DATA=hash_data,
        TOP_VIDEOS_ROWS=top_rows,
        GROWTH_ROWS=growth_rows,
    )

    output_path.write_text(html, encoding="utf-8")
    return output_path
