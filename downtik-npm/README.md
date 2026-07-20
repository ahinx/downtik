# Downtik

**TikTok Bulk Video Downloader & Viral Intelligence CLI**

Download semua video dari akun TikTok. Lengkap dengan metadata, viral score analysis, dan dashboard interaktif. Hasil download terpisah per folder `@username`.

## Install

```bash
npm install -g downtik
```

Setelah install, `downtik` tersedia di PATH dan bisa dipanggil dari mana saja.

## Cara Pakai

```bash
# Mode interaktif
downtik

# Download 1 akun
downtik @tiktok

# Download beberapa akun
downtik @akun1 @akun2 @akun3

# Dengan filter
downtik @akun1 --min-views 50000 --max-videos 20 --dedup

# Metadata lengkap
downtik @akun1 --meta-full

# Batch dari file
downtik --file daftar_akun.txt

# Track sound trending
downtik --track-sound SOUND_ID

# Bantuan
downtik --help
```

## Output

```
./downloads/
  ├── @akun1/
  │   ├── metadata.json
  │   ├── metadata.csv
  │   └── video_xxx.mp4
  ├── @akun2/...
  └── reports/
      ├── full_analysis.csv       ← Semua analisis dalam 1 file
      └── viral_dashboard.html    ← Dashboard interaktif
```

## Fitur

- Download semua video dari akun TikTok
- FHD (1080p) priority, auto fallback
- Skip duplikat (via `_downloaded.json`)
- Filter: `--min-views`, `--max-videos`, `--dedup`
- Viral Score formula untuk ranking potensi viral
- Cross-account analysis: trending sounds, hashtags, posting pattern
- Dashboard HTML interaktif (Chart.js)
- Growth tracker (snapshot per run)
- Sound tracker mode
- Multi akun parallel (default 2)

## Update

```bash
npm update -g downtik
```

## Uninstall

```bash
npm uninstall -g downtik
```

## License

MIT
