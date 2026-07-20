import sys
import asyncio
import json
import os
from pathlib import Path
from datetime import datetime

from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich.align import Align
from rich import box

from . import __version__
from .errors import DowntikError, PlaywrightNotInstalledError
from .config import (
    find_config,
    load_config,
    init_config as _init_config,
    merge_config,
    CONFIG_FILENAME,
)
from .downloader import Downloader
from .tracker import Tracker
from .metadata import (
    export_metadata_json,
    export_metadata_csv,
    get_metadata_filename,
    build_metadata_from_video,
    merge_basic_with_full,
)
from .analyzer import Analyzer
from .dashboard import generate_dashboard
from .completion import install_completion, detect_shell

console = Console(legacy_windows=False)


def _safe(text: str, maxlen: int = 200) -> str:
    return text.encode("ascii", "ignore").decode("ascii")[:maxlen]


def print_banner():
    letters = "DOWNTIK"
    top = " ".join("+-+" for _ in letters)
    bot = " ".join("+-+" for _ in letters)

    grid = Text()
    grid.append(top, style="cyan")
    grid.append("\n")
    for i, ch in enumerate(letters):
        if i > 0:
            grid.append(" ", style="cyan")
        grid.append("|", style="cyan")
        grid.append(ch, style="bold bright_magenta")
        grid.append("|", style="cyan")
    grid.append("\n")
    grid.append(bot, style="cyan")

    content = Text.assemble(
        grid,
        "\n",
        ("TikTok Video Downloader", "white"),
        "\n",
        (f"v{__version__}", "dim white"),
    )

    console.print(
        Panel(
            Align.center(content),
            box=box.ASCII,
            border_style="cyan",
            padding=(1, 2),
        )
    )


def print_help():
    print_banner()
    console.print()
    help_text = Text.assemble(
        ("PENGGUNAAN\n", "bold cyan"),
        ("  downtik                       ", "white"),
        ("Mode interaktif\n", "dim"),
        ("  downtik @akun1 @akun2        ", "white"),
        ("Download langsung\n", "dim"),
        ("  downtik --batch daftar.txt   ", "white"),
        ("Batch dari file\n", "dim"),
        ("  downtik --help               ", "white"),
        ("Bantuan ini\n\n", "dim"),
        ("OPSI\n", "bold cyan"),
        ("  --force           ", "white"),
        ("Download ulang semua video\n", "dim"),
        ("  --meta-full       ", "white"),
        ("Metadata lengkap (like, comment, dll)\n", "dim"),
        ("  --meta-adv        ", "white"),
        ("Metadata advanced (butuh Playwright)\n", "dim"),
        ("  --min-views N     ", "white"),
        ("Filter views minimum\n", "dim"),
        ("  --max-videos N    ", "white"),
        ("Batasi jumlah video\n", "dim"),
        ("  --dedup           ", "white"),
        ("Skip duplikat antar akun\n", "dim"),
        ("  --track-sound ID  ", "white"),
        ("Lacak sound tertentu\n", "dim"),
        ("  --init-config     ", "white"),
        ("Buat file konfigurasi\n", "dim"),
        ("  --install-completion ", "white"),
        ("Install autocompletion shell\n\n", "dim"),
        ("CONTOH\n", "bold cyan"),
        ("  downtik @tiktok @nike\n", "white"),
        ("  downtik @akun1 --meta-full --min-views 50000\n", "white"),
        ("  downtik --file akun.txt --dedup\n", "white"),
    )
    console.print(Panel(help_text, box=box.ASCII, border_style="cyan", padding=(1, 2)))


def parse_args(args: list[str] | None = None) -> dict:
    if args is None:
        args = sys.argv[1:]

    parsed = {
        "usernames": [],
        "batch_file": None,
        "force": False,
        "meta_level": "basic",
        "full_meta": False,
        "adv_meta": False,
        "min_views": 0,
        "max_videos": 0,
        "dedup": False,
        "output_dir": "./downloads",
        "max_concurrent": 2,
        "delay_min": 2,
        "delay_max": 5,
        "track_sound": None,
        "init_config": False,
        "install_completion": False,
        "version": False,
    }

    i = 0
    while i < len(args):
        arg = args[i]
        if arg in ("--help", "-h"):
            print_help()
            sys.exit(0)
        elif arg in ("--version", "-v"):
            parsed["version"] = True
        elif arg == "--force":
            parsed["force"] = True
        elif arg == "--meta-full":
            parsed["meta_level"] = "full"
            parsed["full_meta"] = True
        elif arg == "--meta-adv":
            parsed["meta_level"] = "adv"
            parsed["adv_meta"] = True
        elif arg == "--dedup":
            parsed["dedup"] = True
        elif arg == "--init-config":
            parsed["init_config"] = True
        elif arg == "--install-completion":
            parsed["install_completion"] = True
        elif arg in ("--min-views",):
            i += 1
            if i < len(args):
                parsed["min_views"] = int(args[i])
        elif arg in ("--max-videos",):
            i += 1
            if i < len(args):
                parsed["max_videos"] = int(args[i])
        elif arg in ("--output-dir",):
            i += 1
            if i < len(args):
                parsed["output_dir"] = args[i]
        elif arg in ("--max-concurrent",):
            i += 1
            if i < len(args):
                parsed["max_concurrent"] = int(args[i])
        elif arg in ("--track-sound",):
            i += 1
            if i < len(args):
                parsed["track_sound"] = args[i]
        elif arg in ("--file", "-f"):
            i += 1
            if i < len(args):
                parsed["batch_file"] = args[i]
        elif arg in ("download", "list"):
            i += 1
            while i < len(args) and not args[i].startswith("--"):
                parsed["usernames"].append(args[i])
                i += 1
            continue
        elif arg == "batch":
            i += 1
            if i < len(args) and not args[i].startswith("--"):
                parsed["batch_file"] = args[i]
        elif arg.startswith("@"):
            parsed["usernames"].append(arg)
        else:
            parsed["usernames"].append(arg)
        i += 1

    return parsed


def resolve_accounts(parsed: dict, config: dict) -> list[str]:
    usernames = []

    batch_file = parsed.get("batch_file") or config.get("batch_file")
    if batch_file:
        filepath = Path(batch_file)
        if filepath.exists():
            content = filepath.read_text(encoding="utf-8")
            for line in content.splitlines():
                line = line.strip().lstrip("@")
                if line and not line.startswith("#"):
                    usernames.append(f"@{line}")
        else:
            console.print(f"[red]File tidak ditemukan: {batch_file}[/red]")

    usernames.extend(parsed.get("usernames", []))
    usernames.extend(config.get("default_accounts", []))

    seen = set()
    unique = []
    for u in usernames:
        u_clean = u.lstrip("@")
        if u_clean not in seen:
            seen.add(u_clean)
            unique.append(f"@{u_clean}")

    return unique


async def async_main(parsed: dict):
    config = load_config()
    merged = merge_config(parsed, config)

    output_dir = Path(merged["output_dir"]).resolve()
    tracker = Tracker(output_dir)
    all_metadata_raw: dict[str, list[dict]] = {}
    all_growth: dict[str, list[dict]] = {}
    all_account_results: list[dict] = []

    usernames = resolve_accounts(parsed, config)

    if not usernames:
        console.print("[yellow]Tidak ada akun.[/yellow]")
        return

    meta_level = merged["meta_level"]

    console.print(f"\n[cyan]Memulai download {len(usernames)} akun...[/cyan]")
    console.print(
        f" Metadata: [bold]{meta_level}[/bold]   Output: [bold]{output_dir}[/bold]\n"
    )

    downloader = Downloader(
        output_dir=str(output_dir),
        delay_min=merged.get("delay_min", 2),
        delay_max=merged.get("delay_max", 5),
        min_views=merged.get("min_views", 0),
        max_videos=merged.get("max_videos", 0),
        dedup=merged.get("dedup", False),
        force=merged.get("force", False),
        meta_level=meta_level,
        on_progress=lambda event, data: _show_progress(event, data),
    )

    results = await downloader.process_accounts(usernames, tracker)

    for result in results:
        if "error" in result:
            console.print(f"  [red]Error: {_safe(result['error'], 120)}[/red]")
            continue

        username = result.get("username", "")
        if not username:
            continue

        all_account_results.append(result)

        all_metadata_raw[f"@{username}"] = []
        user_folder = output_dir / f"@{username}"

        videos = downloader.fetch_video_list(username)

        metadata_list = []
        for v in videos:
            meta = build_metadata_from_video(v)
            if meta_level in ("full", "adv"):
                full_meta = downloader.fetch_video_metadata(username, v["id"])
                if full_meta:
                    meta.update(full_meta)
            metadata_list.append(meta)

        if metadata_list:
            json_name = get_metadata_filename(meta_level, "json")
            csv_name = get_metadata_filename(meta_level, "csv")

            for v, meta in zip(videos, metadata_list):
                safe_title = downloader._sanitize_filename(v.get("title", v["id"]))
                meta["filename"] = f"video_{v['id']}_{safe_title}.mp4"

            export_metadata_json(metadata_list, user_folder / json_name)
            export_metadata_csv(metadata_list, user_folder / csv_name)
            all_metadata_raw[f"@{username}"] = metadata_list

            tracker.save_growth_snapshot(f"@{username}", metadata_list)
            growth = tracker.get_growth_diff(f"@{username}")
            if growth:
                all_growth[f"@{username}"] = growth

    if all_metadata_raw:
        console.print("\n[cyan]Menganalisis data...[/cyan]")
        analyzer = Analyzer(output_dir)
        analyzer.analyze(all_metadata_raw, all_growth if all_growth else None)

        console.print("[cyan]Membuat dashboard...[/cyan]")
        dashboard_path = generate_dashboard(
            all_metadata_raw, all_growth if all_growth else None
        )
        console.print(f"  [green]Dashboard: {dashboard_path}[/green]")

    total_downloaded = sum(r.get("downloaded", 0) for r in all_account_results)
    total_skipped = sum(r.get("skipped", 0) for r in all_account_results)
    total_failed = sum(r.get("failed", 0) for r in all_account_results)

    summary = Text.assemble(
        ("SELESAI\n", "bold green"),
        (f"\n  {total_downloaded} video berhasil  ", "bold white"),
        (f"{total_skipped} skipped  ", "yellow"),
        (
            f"{total_failed} gagal\n" if total_failed else "\n",
            "red" if total_failed else "",
        ),
        ("\n  Output: ", "white"),
        (f"{output_dir}\n", "bold cyan"),
        ("  CSV: ", "white"),
        (f"{output_dir}/reports/full_analysis.csv\n", "bold cyan"),
        ("  Dashboard: ", "white"),
        (f"{output_dir}/reports/viral_dashboard.html\n", "bold cyan"),
    )

    console.print()
    console.print(
        Panel(
            Align.center(summary),
            box=box.ASCII,
            border_style="green",
            padding=(1, 2),
        )
    )

    while True:
        try:
            again = input("\nTambah akun lagi? (y/n): ").strip().lower()
            if again == "y":
                new_input = input("Masukkan username: ").strip()
                if new_input:
                    new_usernames = [
                        f"@{u.strip().lstrip('@')}"
                        for u in new_input.split()
                        if u.strip()
                    ]
                    parsed["usernames"] = new_usernames
                    await async_main(parsed)
                return
            else:
                console.print(
                    "\n[green]Terima kasih telah menggunakan Downtik![/green]"
                )
                return
        except (EOFError, KeyboardInterrupt):
            console.print()
            return


def _show_progress(event: str, data: dict):
    if event == "fetching":
        console.print(
            f"  [yellow]~[/yellow] Mendapatkan daftar [bold]@{data['username']}[/bold]..."
        )
    elif event == "downloading":
        username = data.get("username", "")
        current = data.get("current", 0)
        total = data.get("total", 0)
        pct = int(current / total * 100) if total else 0
        bar = "#" * (pct // 5) + "." * (20 - pct // 5)
        console.print(
            f"  [cyan]\\\\[/cyan] @{username} [{current}/{total}] {bar} {pct}%"
        )
    elif event == "skip":
        console.print(f"  [dim]>[/dim] @{data['username']} - skipped")
    elif event == "done":
        d = data.get("downloaded", 0)
        s = data.get("skipped", 0)
        f = data.get("failed", 0)
        console.print(
            f"  [green]done[/green] @{data['username']} - {d} ok, {s} skip, {f} fail"
        )
    elif event == "error":
        console.print(
            f"  [red]error[/red] @{data.get('username', '')}: {data.get('error', '')}"
        )
    elif event == "no_videos":
        console.print(f"  [yellow]![/yellow] @{data['username']} - Tidak ada video")


def main():
    args = sys.argv[1:]

    if not args:
        from .tui import DowntikTUI

        tui = DowntikTUI()
        asyncio.run(tui.run())
        return

    parsed = parse_args(args)

    if parsed["version"]:
        console.print(f"downtik v{__version__}")
        return

    if parsed["init_config"]:
        path = _init_config()
        console.print(f"[green]Config dibuat: {path}[/green]")
        return

    if parsed["install_completion"]:
        shell = detect_shell()
        msg = install_completion(shell)
        console.print(msg)
        return

    track_sound = parsed.get("track_sound")
    if track_sound:
        print_banner()
        console.print(f"\n[cyan]Sound Tracker: {track_sound}[/cyan]\n")
        from .sound_tracker import SoundTracker

        st = SoundTracker(
            sound_id=track_sound,
            on_progress=lambda event, data: _show_progress(event, data),
        )
        result = asyncio.run(st.run())
        console.print(f"\n[green]Selesai! {result.get('downloaded', 0)} video[/green]")
        return

    print_banner()
    asyncio.run(async_main(parsed))


if __name__ == "__main__":
    main()
