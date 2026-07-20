class DowntikError(Exception):
    """Base exception for downtik"""


class AccountNotFoundError(DowntikError):
    def __init__(self, username: str):
        self.username = username
        super().__init__(f"Akun @{username} tidak ditemukan (404)")


class NoVideosError(DowntikError):
    def __init__(self, username: str):
        self.username = username
        super().__init__(f"Tidak ada video ditemukan untuk @{username}")


class DownloadError(DowntikError):
    def __init__(self, video_id: str, username: str, reason: str = ""):
        self.video_id = video_id
        self.username = username
        super().__init__(f"Gagal download video {video_id} dari @{username}: {reason}")


class MetadataError(DowntikError):
    def __init__(self, video_id: str, reason: str = ""):
        super().__init__(f"Gagal ambil metadata video {video_id}: {reason}")


class ConfigError(DowntikError):
    def __init__(self, reason: str):
        super().__init__(f"Config error: {reason}")


class PlaywrightNotInstalledError(DowntikError):
    def __init__(self):
        super().__init__(
            "Playwright tidak terinstall. Jalankan: pip install downtik[full] && playwright install"
        )


class SoundNotFoundError(DowntikError):
    def __init__(self, sound_id: str):
        self.sound_id = sound_id
        super().__init__(f"Sound {sound_id} tidak ditemukan")
