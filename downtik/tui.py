import asyncio
import random
import sys
import threading
import queue
from pathlib import Path
from typing import List

from rich.console import Console
from rich.live import Live

from . import __version__

console = Console(legacy_windows=False)


def _safe(text: str, maxlen: int = 200) -> str:
    return text.encode("ascii", "ignore").decode("ascii")[:maxlen]


def _banner() -> str:
    return (
        "========================================\n"
        "  Downtik v{}\n"
        "  TikTok Video Downloader\n"
        "========================================".format(__version__)
    )


def _config_line(config: dict) -> str:
    parts = [f"meta:{config['meta_level']}"]
    if config["min_views"]:
        parts.append(f"min-views:{config['min_views']}")
    if config["max_videos"]:
        parts.append(f"max-videos:{config['max_videos']}")
    if config["force"]:
        parts.append("force:yes")
    if config["dedup"]:
        parts.append("dedup:yes")
    parts.append(f"concurrent:{config['max_concurrent']}")
    return " | ".join(parts)


class Account:
    def __init__(self, name: str):
        self.name = name
        self.status = "queued"
        self.total = 0
        self.current = 0
        self.downloaded = 0
        self.skipped = 0
        self.failed = 0
        self.error_msg = ""


class DowntikTUI:
    def __init__(self):
        self.accounts: List[Account] = []
        self.config = {
            "meta_level": "basic",
            "force": False,
            "dedup": False,
            "min_views": 0,
            "max_videos": 0,
            "max_concurrent": 3,
            "output_dir": "./downloads",
        }

    def _print_header(self):
        console.print(_banner())
        console.print(f"  {_config_line(self.config)}")
        console.print()

    def _parse_accounts(self, raw: str) -> List[str]:
        tokens = raw.split()
        new_names = []
        i = 0
        while i < len(tokens):
            t = tokens[i]
            if t.startswith("@"):
                name = t.lstrip("@")
                already = any(
                    a.name.lower() == f"@{name.lower()}" for a in self.accounts
                )
                if not already:
                    self.accounts.append(Account(f"@{name}"))
                    new_names.append(name)
                i += 1
            elif t == "--meta-full":
                self.config["meta_level"] = "full"
                i += 1
            elif t == "--meta-adv":
                self.config["meta_level"] = "adv"
                i += 1
            elif t == "--force":
                self.config["force"] = True
                i += 1
            elif t == "--dedup":
                self.config["dedup"] = True
                i += 1
            elif t == "--min-views" and i + 1 < len(tokens):
                try:
                    self.config["min_views"] = int(tokens[i + 1])
                    i += 2
                except ValueError:
                    i += 1
            elif t == "--max-videos" and i + 1 < len(tokens):
                try:
                    self.config["max_videos"] = int(tokens[i + 1])
                    i += 2
                except ValueError:
                    i += 1
            elif t == "--max-concurrent" and i + 1 < len(tokens):
                try:
                    self.config["max_concurrent"] = int(tokens[i + 1])
                    i += 2
                except ValueError:
                    i += 1
            else:
                i += 1
        return new_names

    def _show_help(self):
        console.print()
        console.print("  Penggunaan:")
        console.print("    @username + flags   Tambah + langsung download")
        console.print("    @akun1 @akun2       Banyak akun sekaligus")
        console.print("    Contoh: @tiktok --meta-full --max-videos 20")
        console.print()
        console.print("  Flags:")
        console.print("    --meta-full        Metadata lengkap")
        console.print("    --meta-adv         Metadata advanced (Playwright)")
        console.print("    --force            Download ulang semua")
        console.print("    --dedup            Skip duplikat")
        console.print("    --min-views N      Filter views minimum")
        console.print("    --max-videos N     Batasi jumlah video")
        console.print("    --max-concurrent N Download parallel max")
        console.print("    help               Bantuan ini")
        console.print("    exit               Keluar")
        console.print()

    def _build_display(self) -> str:
        lines = []
        for acc in self.accounts:
            if acc.status == "queued":
                lines.append(f"  {acc.name:18} queued...")
            elif acc.status == "fetching":
                lines.append(f"  {acc.name:18} fetching...")
            elif acc.status == "downloading":
                pct = int(acc.current / acc.total * 100) if acc.total else 0
                bar_w = 20
                filled = int((pct / 100) * bar_w)
                bar = "#" * filled + "." * (bar_w - filled)
                lines.append(
                    f"  {acc.name:18} [{bar}] {pct}% [{acc.current}/{acc.total}]"
                )
            elif acc.status == "done":
                lines.append(
                    f"  {acc.name:18} done  "
                    f"{acc.downloaded} dl, {acc.skipped} skip, {acc.failed} fail"
                )
            elif acc.status == "error":
                err = _safe(acc.error_msg, 40)
                lines.append(f"  {acc.name:18} error: {err}")

        if lines:
            lines.append("====================")

        lines.append("> ")

        return "\n".join(lines)

    def _build_final_display(self) -> str:
        lines = []
        for acc in self.accounts:
            if acc.status == "done":
                lines.append(
                    f"  {acc.name:18} done  "
                    f"{acc.downloaded} dl, {acc.skipped} skip, {acc.failed} fail"
                )
            elif acc.status == "error":
                err = _safe(acc.error_msg, 50)
                lines.append(f"  {acc.name:18} error: {err}")
            else:
                lines.append(f"  {acc.name:18} {acc.status}")

        lines.append("====================")
        lines.append("")
        lines.append("  SELESAI")
        lines.append("")
        return "\n".join(lines)

    async def _process_one(self, acc: Account, semaphore: asyncio.Semaphore):
        from .downloader import Downloader
        from .tracker import Tracker

        output_dir = Path(self.config["output_dir"]).resolve()
        tracker = Tracker(output_dir)

        downloader = Downloader(
            output_dir=str(output_dir),
            delay_min=2,
            delay_max=5,
            min_views=self.config["min_views"],
            max_videos=self.config["max_videos"],
            dedup=self.config["dedup"],
            force=self.config["force"],
            meta_level=self.config["meta_level"],
            max_concurrent=1,
            on_progress=lambda e, d: None,
        )

        async with semaphore:
            username = acc.name.lstrip("@")
            try:
                acc.status = "fetching"
                videos = await asyncio.to_thread(downloader.fetch_video_list, username)
                videos = downloader._apply_filters(videos)
                acc.total = len(videos)

                if acc.total == 0:
                    acc.status = "done"
                    return

                existing_ids = await asyncio.to_thread(
                    tracker.get_downloaded_ids, username
                )

                for i, video in enumerate(videos, 1):
                    acc.current = i

                    if video["id"] in existing_ids and not self.config["force"]:
                        acc.skipped += 1
                        continue

                    try:
                        await asyncio.to_thread(
                            downloader.download_video, username, video
                        )
                        acc.downloaded += 1
                        await asyncio.to_thread(
                            tracker.mark_downloaded, username, video["id"]
                        )
                    except Exception:
                        acc.failed += 1

                    if i < acc.total:
                        await asyncio.sleep(random.uniform(2, 5))

                await asyncio.to_thread(tracker.save, username)
                acc.status = "done"

            except Exception as e:
                acc.status = "error"
                acc.error_msg = str(e)

    async def run(self):
        self._print_header()
        console.print("  Ketik @username + flags, Enter = langsung download")
        console.print("  exit = keluar")
        console.print()

        input_queue: queue.Queue[str | None] = queue.Queue()

        def input_reader():
            while True:
                try:
                    raw = sys.stdin.readline()
                    if not raw:
                        input_queue.put(None)
                        break
                    input_queue.put(raw.strip())
                except Exception:
                    input_queue.put(None)
                    break

        threading.Thread(target=input_reader, daemon=True).start()

        semaphore = asyncio.Semaphore(self.config["max_concurrent"])
        active_tasks: list[asyncio.Task] = []

        with Live(console=console, refresh_per_second=4) as live:
            live.update(self._build_display())

            while True:
                # Process input
                while not input_queue.empty():
                    raw = input_queue.get_nowait()

                    if raw is None:
                        if active_tasks:
                            await asyncio.gather(*active_tasks, return_exceptions=True)
                        live.update(self._build_final_display())
                        return

                    if not raw:
                        continue

                    if raw.lower() in ("exit", "quit", "q"):
                        if active_tasks:
                            await asyncio.gather(*active_tasks, return_exceptions=True)
                        live.update(self._build_final_display())
                        return

                    if raw.lower() in ("help", "--help", "-h"):
                        live.stop()
                        self._show_help()
                        live.start()
                        continue

                    old_count = len(self.accounts)
                    new_names = self._parse_accounts(raw)

                    if not new_names:
                        continue

                    for acc in self.accounts[old_count:]:
                        acc.status = "queued"
                        task = asyncio.create_task(self._process_one(acc, semaphore))
                        active_tasks.append(task)

                # Update display
                live.update(self._build_display())

                await asyncio.sleep(0.3)
