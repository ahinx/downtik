import os
import shutil
import subprocess
from pathlib import Path


SUPPORTED_SHELLS = ["bash", "zsh", "fish", "powershell"]

BASH_COMPLETION = """_downtik_completion() {
    local cur prev opts
    COMPREPLY=()
    cur="${COMP_WORDS[COMP_CWORD]}"
    prev="${COMP_WORDS[COMP_CWORD-1]}"
    opts="download list batch --help --force --meta-full --meta-adv --min-views --max-videos --dedup --min-date --output-dir --max-concurrent --track-sound --init-config --install-completion --file --version"
    
    if [[ ${cur} == * ]] ; then
        COMPREPLY=( $(compgen -W "${opts}" -- ${cur}) )
        return 0
    fi
}
complete -F _downtik_completion downtik
"""

ZSH_COMPLETION = """#compdef downtik
_downtik() {
    local -a opts
    opts=(
        'download:Download videos from TikTok account'
        'list:Download from multiple accounts'
        'batch:Download from file list'
        '--help:Show help'
        '--force:Force re-download all videos'
        '--meta-full:Get full metadata (like, comment, share, save)'
        '--meta-adv:Get advanced metadata (requires Playwright)'
        '--min-views:Minimum views filter'
        '--max-videos:Maximum videos per account'
        '--dedup:Deduplicate videos across accounts'
        '--output-dir:Output directory'
        '--track-sound:Track specific sound ID'
        '--init-config:Initialize config file'
        '--install-completion:Install shell completion'
        '--version:Show version'
    )
    _arguments $opts
}
_downtik "$@"
"""

FISH_COMPLETION = """function _downtik
    set -l commands download list batch
    complete -c downtik -f -a "download" -d "Download videos from TikTok account"
    complete -c downtik -f -a "list" -d "Download from multiple accounts"
    complete -c downtik -f -a "batch" -d "Download from file list"
    complete -c downtik -s h -l help -d "Show help"
    complete -c downtik -l force -d "Force re-download all videos"
    complete -c downtik -l meta-full -d "Get full metadata"
    complete -c downtik -l meta-adv -d "Get advanced metadata (requires Playwright)"
    complete -c downtik -l min-views -d "Minimum views filter"
    complete -c downtik -l max-videos -d "Maximum videos per account"
    complete -c downtik -l dedup -d "Deduplicate videos across accounts"
    complete -c downtik -l output-dir -d "Output directory"
    complete -c downtik -l track-sound -d "Track specific sound ID"
    complete -c downtik -l init-config -d "Initialize config file"
    complete -c downtik -l install-completion -d "Install shell completion"
    complete -c downtik -l version -d "Show version"
end
"""

POWERSHELL_COMPLETION = """Register-ArgumentCompleter -Native -CommandName 'downtik' -ScriptBlock {
    param($wordToComplete, $commandAst, $cursorPosition)
    $commands = @{
        'download' = 'Download videos from TikTok account'
        'list' = 'Download from multiple accounts'
        'batch' = 'Download from file list'
        '--help' = 'Show help'
        '--force' = 'Force re-download all videos'
        '--meta-full' = 'Get full metadata'
        '--meta-adv' = 'Get advanced metadata (requires Playwright)'
        '--min-views' = 'Minimum views filter'
        '--max-videos' = 'Maximum videos per account'
        '--dedup' = 'Deduplicate videos across accounts'
        '--output-dir' = 'Output directory'
        '--track-sound' = 'Track specific sound ID'
        '--init-config' = 'Initialize config file'
        '--install-completion' = 'Install shell completion'
        '--version' = 'Show version'
    }
    $commands.Keys | Where-Object { $_ -like "$wordToComplete*" } | ForEach-Object {
        [System.Management.Automation.CompletionResult]::new($_, $_, 'ParameterName', $commands[$_])
    }
}
"""


COMPLETION_SCRIPTS = {
    "bash": (BASH_COMPLETION, ".bashrc", "~/.bashrc"),
    "zsh": (ZSH_COMPLETION, ".zshrc", "~/.zshrc"),
    "fish": (
        FISH_COMPLETION,
        "config/fish/completions/downtik.fish",
        "~/.config/fish/completions/",
    ),
    "powershell": (POWERSHELL_COMPLETION, "", "PowerShell profile"),
}


def detect_shell() -> str:
    shell = os.environ.get("SHELL", "").lower()
    if "zsh" in shell:
        return "zsh"
    elif "bash" in shell:
        return "bash"
    elif "fish" in shell:
        return "fish"
    elif "powershell" in os.environ.get("PSModulePath", ""):
        return "powershell"
    return "bash"


def install_completion(shell: str | None = None) -> str:
    if shell is None:
        shell = detect_shell()

    if shell not in COMPLETION_SCRIPTS:
        supported = ", ".join(COMPLETION_SCRIPTS.keys())
        return f"Shell '{shell}' tidak didukung. Support: {supported}"

    script, rc_file, rc_path_display = COMPLETION_SCRIPTS[shell]

    if shell == "fish":
        fish_dir = Path.home() / ".config" / "fish" / "completions"
        fish_dir.mkdir(parents=True, exist_ok=True)
        dest = fish_dir / "downtik.fish"
        dest.write_text(script, encoding="utf-8")
        return f"Completion terinstall: {dest}"

    elif shell == "powershell":
        profile_cmd = "New-Item -Path $PROFILE -ItemType File -Force"
        add_cmd = f'Add-Content -Path $PROFILE -Value "`n{script}"'
        return f"Jalankan di PowerShell:\n{profile_cmd}\n{add_cmd}"

    else:
        rc_path = Path.home() / rc_file
        marker = "# downtik completion"

        if rc_path.exists() and marker in rc_path.read_text(encoding="utf-8"):
            return f"Completion sudah terinstall di {rc_path_display}"

        with open(rc_path, "a", encoding="utf-8") as f:
            f.write(f"\n\n{marker}\n{script}\n")

        return f"Completion terinstall di {rc_path_display}. Jalankan: source {rc_path_display}"
