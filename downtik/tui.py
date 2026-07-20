import asyncio
import sys
import random
import time
from pathlib import Path

from rich.console import Console
from rich.table import Table
from rich.text import Text
from rich import box
from rich.prompt import Prompt

from . import __version__

console = Console()

BANNER_TEXT = """
+--------------------------------------------------------------------+
|                     DOWNTIK v{version: <24}|
|              TikTok Bulk Video Downloader                          |
+--------------------------------------------------------------------+
""".format(version=__version__)

BANNER = Text(BANNER_TEXT, style="bold cyan")


class DowntikTUI:
    def __init__(self):
        self.accounts: dict[str, dict] = {}
        self.queue: list[str] = []
        self._done_accounts: list[str] = []
        self._lock = asyncio.Lock()

    async def run(self):
        console.clear()
        console.print(BANNER, style="bold cyan")
        console.print(
            " Output: [bold yellow]./downloads/@username/[/bold yellow] (folder terpisah per akun)"
        )
        console.print()

        while True:
            raw = Prompt.ask(
                " [bold green]Masukkan username[/bold green] (pisahkan spasi, atau [bold]done[/bold] untuk mulai)"
            ).strip()

            if not raw:
                continue

            if raw.lower() in ("done", "start", ""):
                if not self.accounts and not self.queue:
                    console.print(
                        "[red]Tidak ada akun. Masukkan minimal 1 username.[/red]"
                    )
                    continue
                break

            usernames = [u.strip().lstrip("@") for u in raw.split() if u.strip()]
            for u in usernames:
                display = f"@{u}"
                if display not in self.accounts and display not in self.queue:
                    self.queue.append(display)

            console.print(
                f" [blue]✓[/blue] {len(usernames)} akun ditambahkan ke antrian. Total: [bold]{len(self.queue)}[/bold]"
            )
            self._render_queue()

        if not self.queue:
            console.print("[red]Tidak ada akun untuk diproses.[/red]")
            return

        console.print(
            f"\n [bold cyan]Memulai download {len(self.queue)} akun...[/bold cyan]\n"
        )
        await self._process_queue()

    def _render_queue(self):
        table = Table(box=box.SIMPLE, header_style="bold cyan", width=60)
        table.add_column("#", style="dim", width=3)
        table.add_column("Username", width=20)
        table.add_column("Status", width=15)

        for i, uname in enumerate(self.queue, 1):
            status = "[yellow]⏳ Antri[/yellow]"
            table.add_row(str(i), uname, status)

        console.print(table)

    async def _process_queue(self):
        max_concurrent = 2
        semaphore = asyncio.Semaphore(max_concurrent)

        async def _process_one(uname: str):
            async with semaphore:
                await self._download_account(uname)

        tasks = [_process_one(uname) for uname in self.queue]
        await asyncio.gather(*tasks, return_exceptions=True)

        self._show_summary()

    async def _download_account(self, username: str):
        from .downloader import Downloader

        self.accounts[username] = {
            "status": "fetching",
            "total": 0,
            "current": 0,
            "progress": 0,
            "title": "",
        }

        downloader = Downloader(
            on_progress=lambda event, data: None,
        )

        try:
            normalized = username.lstrip("@")
            videos = downloader.fetch_video_list(normalized)
            total = len(videos)

            self.accounts[username] = {
                "status": "downloading",
                "total": total,
                "current": 0,
                "progress": 0,
                "title": videos[0].get("title", "") if videos else "",
            }

            for i, video in enumerate(videos, 1):
                self.accounts[username].update(
                    {
                        "current": i,
                        "progress": int(i / total * 100),
                        "title": video.get("title", ""),
                    }
                )

                try:
                    downloader.download_video(normalized, video)
                except:
                    pass

                if i < total:
                    import random, time

                    time.sleep(random.uniform(1, 3))

            self.accounts[username]["status"] = "done"
            self.accounts[username]["progress"] = 100
            self._done_accounts.append(username)

        except Exception as e:
            self.accounts[username]["status"] = "error"
            self.accounts[username]["error"] = str(e)

    def _show_summary(self):
        console.clear()
        console.print(BANNER, style="bold cyan")
        console.print("\n[bold green]DOWNLOAD SELESAI[/bold green]\n")

        table = Table(box=box.SIMPLE, header_style="bold")
        table.add_column("Account", width=20)
        table.add_column("Status", width=15)
        table.add_column("Videos", width=10)

        success = 0
        failed = 0
        for uname, data in self.accounts.items():
            if data["status"] == "done":
                status = "[green]✅ Selesai[/green]"
                success += 1
            else:
                status = f"[red]❌ Gagal: {data.get('error', 'unknown')}[/red]"
                failed += 1
            table.add_row(uname, status, str(data.get("total", 0)))

        console.print(table)
        console.print(
            f"\n [bold]{success}[/bold] akun berhasil, [bold]{failed}[/bold] gagal"
        )
        console.print(
            f" 📁 Output: [bold yellow]{Path.cwd() / 'downloads'}[/bold yellow]"
        )
        console.print()

        while True:
            again = Prompt.ask(
                " [bold cyan]Tambah akun lagi?[/bold cyan] (y/n)", default="n"
            )
            if again.lower() == "y":
                self.queue.clear()
                self.accounts.clear()
                self._done_accounts.clear()
                asyncio.create_task(self.run())
                return
            else:
                console.print("\n[bold]Terima kasih telah menggunakan Downtik![/bold]")
                console.print(
                    " 📊 Report & dashboard: [bold yellow]./downloads/reports/[/bold yellow]\n"
                )
                return
