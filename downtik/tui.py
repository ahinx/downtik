import asyncio
import random
from pathlib import Path

from rich.console import Console
from rich.text import Text
from rich.live import Live
from rich.prompt import Prompt

from . import __version__

console = Console(legacy_windows=False)


def _bar(pct: int, w: int = 10) -> str:
    f = pct * w // 100
    return f"[green]{'#' * f}[/green][dim]{'.' * (w - f)}[/dim]"


class DowntikTUI:
    def __init__(self):
        self.queue: list[str] = []
        self.results: dict[str, dict] = {}
        self.config = {
            "meta_level": "basic",
            "force": False,
            "dedup": False,
            "min_views": 0,
            "max_videos": 0,
            "max_concurrent": 2,
            "output_dir": "./downloads",
        }
        self._status_lines: list[str] = []

    def _config_line(self) -> str:
        c = self.config
        parts = [f"meta:[cyan]{c['meta_level']}[/]"]
        if c["min_views"]:
            parts.append(f"min-view:[yellow]{c['min_views']}[/]")
        if c["max_videos"]:
            parts.append(f"max-video:[yellow]{c['max_videos']}[/]")
        if c["force"]:
            parts.append("force:[red]yes[/]")
        if c["dedup"]:
            parts.append("dedup:[red]yes[/]")
        return " | ".join(parts)

    def _render(self) -> str:
        lines = []
        lines.append(
            "[bold cyan]DOWNTIK[/] [dim]TikTok Downloader v{}[/]".format(__version__)
        )
        lines.append("")
        if not self.queue and not self.results:
            lines.append("[dim]Belum ada akun[/]")
        else:
            for uname in list(
                dict.fromkeys(list(self.queue) + list(self.results.keys()))
            ):
                if uname in self.results:
                    r = self.results[uname]
                    st = r.get("status", "done")
                    total = r.get("total", 0)
                    cur = r.get("current", total)
                    pct = r.get("progress", 100)
                    bar = _bar(pct)
                    if st == "done":
                        status = "[green]done[/]"
                    elif st == "error":
                        status = "[red]error[/]"
                    else:
                        status = f"[cyan]download {cur}/{total}[/]"
                    lines.append(
                        f"  {uname:{12}} {cur:>3}/{total:<3} {bar} {pct:>3}%  {status}"
                    )
                elif uname in self.queue:
                    lines.append(f"  {uname:{12}} [dim]antri[/]")
        return "\n".join(lines)

    async def run(self):
        while True:
            console.clear()
            console.print(self._render())
            console.print()
            console.print(
                "[dim]Masukkan @username + --flag | [yellow]done[/] mulai | [yellow]--help[/] bantuan[/]"
            )

            raw = await asyncio.to_thread(Prompt.ask, "")

            if raw.lower() == "--help":
                console.print()
                flags = [
                    ("--meta-full", "Metadata lengkap"),
                    ("--meta-adv", "Metadata advanced"),
                    ("--force", "Download ulang semua"),
                    ("--min-views N", "Filter views minimum"),
                    ("--max-videos N", "Batasi jumlah video"),
                    ("--dedup", "Skip duplikat"),
                    ("--max-concurrent N", "Download parallel"),
                ]
                for f, d in flags:
                    console.print(f"  [bold]{f}[/]  [dim]{d}[/]")
                console.print()
                await asyncio.to_thread(input, "Tekan Enter...")
                continue

            if raw.lower() in ("done", "start"):
                if not self.queue:
                    console.print("[red]Minimal 1 akun.[/]")
                    await asyncio.sleep(1)
                    continue
                break

            tokens = raw.split()
            i = 0
            has_user = False
            while i < len(tokens):
                t = tokens[i]
                if t.startswith("@"):
                    u = f"@{t.strip().lstrip('@')}"
                    if u not in self.queue and u not in self.results:
                        self.queue.append(u)
                    has_user = True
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
                    except:
                        i += 1
                elif t == "--max-videos" and i + 1 < len(tokens):
                    try:
                        self.config["max_videos"] = int(tokens[i + 1])
                        i += 2
                    except:
                        i += 1
                elif t == "--max-concurrent" and i + 1 < len(tokens):
                    try:
                        self.config["max_concurrent"] = int(tokens[i + 1])
                        i += 2
                    except:
                        i += 1
                else:
                    i += 1

            if not has_user:
                console.print(f"[red]?[/] {raw}")
                await asyncio.sleep(0.5)

        if not self.queue:
            return

        output_dir = Path(self.config["output_dir"]).resolve()
        max_conc = self.config["max_concurrent"]

        with Live(console=console, refresh_per_second=4, screen=False) as live:
            sem = asyncio.Semaphore(max_conc)

            async def _proc(uname: str):
                async with sem:
                    if uname in self.queue:
                        self.queue.remove(uname)
                    self.results[uname] = {
                        "status": "mulai",
                        "total": 0,
                        "current": 0,
                        "progress": 0,
                    }

                    from .downloader import Downloader

                    c = self.config
                    dl = Downloader(
                        output_dir=str(output_dir),
                        delay_min=2,
                        delay_max=5,
                        min_views=c["min_views"],
                        max_videos=c["max_videos"],
                        dedup=c["dedup"],
                        force=c["force"],
                        meta_level=c["meta_level"],
                        max_concurrent=1,
                        on_progress=lambda e, d: None,
                    )

                    try:
                        norm = uname.lstrip("@")
                        videos = dl.fetch_video_list(norm)
                        videos = dl._apply_filters(videos)
                        total = len(videos)
                        self.results[uname] = {
                            "status": "download",
                            "total": total,
                            "current": 0,
                            "progress": 0,
                        }

                        for i, video in enumerate(videos, 1):
                            self.results[uname].update(
                                {"current": i, "progress": int(i / total * 100)}
                            )
                            try:
                                dl.download_video(norm, video)
                            except:
                                pass
                            if i < total:
                                await asyncio.sleep(random.uniform(2, 5))

                        self.results[uname]["status"] = "done"
                        self.results[uname]["progress"] = 100
                        self.results[uname]["downloaded"] = total
                    except Exception:
                        self.results[uname]["status"] = "error"
                        self.results[uname]["downloaded"] = 0

            await asyncio.gather(
                *[_proc(u) for u in list(self.queue)], return_exceptions=True
            )
            live.update(self._render())

        console.print()
        console.print("[bold green]SELESAI[/]")
        for u, r in self.results.items():
            d = r.get("downloaded", 0)
            s = "[green]done[/]" if r.get("status") == "done" else "[red]error[/]"
            console.print(f"  {u} {s}  {d} video")
        console.print(f"\n[dim]Output: {output_dir}[/]")
