import os
import shutil
import subprocess
import sys
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional


@dataclass
class Message:
    role: str  # "user" or "assistant"
    content: str
    timestamp: str = ""


@dataclass
class Conversation:
    id: str
    title: str
    messages: List[Message]
    source_ai: str
    created_at: str
    cwd: str = ""


def _candidate_dirs() -> List[Path]:
    """Returns directories where CLIs are commonly installed, beyond PATH."""
    dirs: List[Path] = []
    home = Path.home()

    if sys.platform == "win32":
        appdata = Path(os.environ.get("APPDATA", home / "AppData" / "Roaming"))
        localappdata = Path(os.environ.get("LOCALAPPDATA", home / "AppData" / "Local"))
        dirs += [
            home / ".local" / "bin",
            appdata / "npm",
            localappdata / "Programs" / "nodejs",
            localappdata / "pnpm",
            home / "scoop" / "shims",
            home / ".volta" / "bin",
        ]
    else:
        dirs += [
            home / ".npm-global" / "bin",
            home / ".local" / "bin",
            home / ".volta" / "bin",
            Path("/usr/local/bin"),
            Path("/usr/bin"),
        ]

    return dirs


def find_executable(name: str) -> Optional[str]:
    """Find an executable by name — checks PATH first, then common install dirs."""
    found = shutil.which(name)
    if found:
        return found

    candidates = [name]
    if sys.platform == "win32":
        candidates = [name + ".cmd", name + ".exe", name]

    for directory in _candidate_dirs():
        for candidate in candidates:
            path = directory / candidate
            if path.exists():
                return str(path)

    return None


class AIProvider(ABC):
    name: str
    _exe: Optional[str] = None

    def _find(self, cmd: str) -> Optional[str]:
        return find_executable(cmd)

    def run(self, args: List[str], **kwargs) -> subprocess.CompletedProcess:
        return subprocess.run(args, **kwargs)

    @abstractmethod
    def is_installed(self) -> bool: ...

    @abstractmethod
    def list_conversations(self) -> List[Conversation]: ...

    @abstractmethod
    def launch_with_conversation(self, conv: Conversation) -> None: ...
