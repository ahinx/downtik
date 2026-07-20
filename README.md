# Downtik

**TikTok Bulk Video Downloader & Viral Intelligence CLI**

Download semua video dari akun TikTok, lengkap dengan metadata viral analytics. Hasil download terpisah per folder `@username`. Bisa digunakan untuk riset konten, analisis competitor, atau arsip pribadi.

## Fitur

| Fitur | Detail |
|-------|--------|
| **Download video** | FHD (1080p) priority, otomatis fallback |
| **Skip duplikat** | Via `_downloaded.json`, tidak download ulang |
| **Multi akun** | Bisa download 2+ akun bersamaan |
| **Filter** | `--min-views`, `--max-videos`, `--dedup` |
| **Metadata** | view, like, comment, share, save, hashtags, sound |
| **Viral Score** | Formula khusus untuk ranking potensi viral |
| **Cross-Account Report** | Trending sounds, hashtags, posting pattern |
| **Dashboard HTML** | Grafik interaktif viral analytics |
| **Growth Tracker** | Track pertumbuhan view/like dari waktu ke waktu |
| **Sound Tracker** | Download semua video dari sound tertentu |
| **Config file** | Simpan preferensi di `downtik.toml` |
| **Shell completion** | Auto-complete untuk bash/zsh/fish/powershell |

## Quick Install

```bash
# Install dari source
git clone https://github.com/username/tiktokscrapevideo2.git
cd tiktokscrapevideo2
pip install .

# Install dengan full features (Playwright untuk meta-adv)
pip install .[full]
playwright install chromium
```

## Cara Pakai

```bash
# Mode interaktif
downtik

# Download 1 akun
downtik @tiktok

# Download beberapa akun
downtik @akun1 @akun2 @akun3

# Download dengan filter
downtik @akun1 --min-views 50000 --max-videos 20 --dedup

# Metadata lengkap
downtik @akun1 --meta-full

# Batch dari file
downtik --file daftar_akun.txt

# Track sound
downtik --track-sound SOUND_ID

# Inisialisasi config
downtik --init-config

# Install autocompletion
downtik --install-completion
```

## Output Structure

```
./downloads/
├── @akun1/
│   ├── _downloaded.json        ← Tracker video ID
│   ├── metadata.json           ← Metadata (JSON)
│   ├── metadata.csv            ← Metadata (CSV)
│   ├── video_abc123_title.mp4
│   └── ...
├── @akun2/
│   └── ...
└── reports/
    ├── full_analysis.csv       ← SATU FILE untuk semua analisis
    │                             (metadata, sounds, hashtags,
    │                              posting pattern, duration, growth)
    └── viral_dashboard.html    ← Dashboard interaktif Chart.js
│   ├── video_abc123_title.mp4
│   └── ...
├── @akun2/
│   └── ...
├── reports/
│   ├── viral_potential_scores.csv
│   ├── trending_sounds.csv
│   ├── hashtag_analysis.csv
│   ├── posting_pattern.csv
│   ├── optimal_duration.csv
│   ├── cross_account_report.md
│   └── viral_dashboard.html    ← Interactive chart dashboard
└── _growth/
    └── @akun1/
        ├── 2026-07-21T10-30-00_snapshot.json
        └── ...
```

## Metadata Levels

| Level | Flag | Data | Kecepatan |
|-------|------|------|-----------|
| **Basic** | (default) | id, title, duration, view_count, upload_date, tags, sound | 1 request/akun |
| **Full** | `--meta-full` | + like, comment, share, save | 1 request/video |
| **Advanced** | `--meta-adv` | + caption text, sound_usage_count, hashtag detail (butuh Playwright) | 2-3 detik/video |

## Dependencies

- **yt-dlp** — Backend downloader (stabil, mature, update rutin)
- **rich** — Tampilan CLI yang rapi
- **playwright** (opsional) — Untuk advanced scraping

## Build Executable (.exe)

```bash
pip install pyinstaller
pyinstaller --onefile --name downtik downtik/cli.py
# Hasil: dist/downtik.exe
```

Atau gunakan GitHub Actions (build.yml) — auto build saat release.

## License

MIT
