import json
import re
import subprocess
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from .base import AIProvider, Conversation, Message


def _now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _sanitize_cwd(path: str) -> str:
    return re.sub(r"[^a-zA-Z0-9]", "-", path).strip("-")


def _extract_text(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return " ".join(
            block.get("text", "")
            for block in content
            if isinstance(block, dict) and block.get("type") == "text"
        ).strip()
    return ""


def _claude_version() -> str:
    try:
        r = subprocess.run(["claude", "--version"], capture_output=True, text=True, timeout=5)
        parts = r.stdout.strip().split()
        return parts[0] if parts else "2.1.159"
    except Exception:
        return "2.1.159"


class ClaudeProvider(AIProvider):
    name = "Claude Code"

    def __init__(self):
        self.projects_dir = Path.home() / ".claude" / "projects"

    def is_installed(self) -> bool:
        try:
            r = subprocess.run(["claude", "--version"], capture_output=True, timeout=5)
            return r.returncode == 0
        except (FileNotFoundError, subprocess.TimeoutExpired):
            return False

    def list_conversations(self) -> List[Conversation]:
        convs = []
        if not self.projects_dir.exists():
            return convs
        for project_dir in self.projects_dir.iterdir():
            if not project_dir.is_dir():
                continue
            for jsonl_file in project_dir.glob("*.jsonl"):
                conv = self._parse(jsonl_file)
                if conv and conv.messages:
                    convs.append(conv)
        convs.sort(key=lambda c: c.created_at, reverse=True)
        return convs

    def _parse(self, path: Path) -> Optional[Conversation]:
        messages: List[Message] = []
        cwd = ""
        first_ts = ""
        try:
            with open(path, encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        ev = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    t = ev.get("type")
                    if t == "user":
                        content = _extract_text(ev.get("message", {}).get("content", ""))
                        if not content or content.startswith("<"):
                            continue
                        ts = ev.get("timestamp", "")
                        messages.append(Message(role="user", content=content, timestamp=ts))
                        if not cwd:
                            cwd = ev.get("cwd", "")
                        if not first_ts:
                            first_ts = ts
                    elif t == "assistant":
                        content = _extract_text(ev.get("message", {}).get("content", []))
                        if content:
                            messages.append(Message(
                                role="assistant",
                                content=content,
                                timestamp=ev.get("timestamp", ""),
                            ))
        except Exception:
            return None
        if not messages:
            return None
        title = messages[0].content[:70]
        return Conversation(
            id=path.stem,
            title=title,
            messages=messages,
            source_ai=self.name,
            created_at=first_ts or str(path.stat().st_mtime),
            cwd=cwd,
        )

    def launch_with_conversation(self, conv: Conversation) -> None:
        cwd = conv.cwd if conv.cwd and Path(conv.cwd).exists() else str(Path.home())
        project_name = _sanitize_cwd(cwd)
        project_dir = self.projects_dir / project_name
        project_dir.mkdir(parents=True, exist_ok=True)

        session_id = str(uuid.uuid4())
        conv_file = project_dir / f"{session_id}.jsonl"
        version = _claude_version()
        parent_uuid = None
        first_user_uuid = None

        # Collect events first so we can write file-history-snapshot before the first user msg
        events = []
        for msg in conv.messages:
            ev_uuid = str(uuid.uuid4())
            ts = msg.timestamp or _now()
            common = {
                "uuid": ev_uuid,
                "parentUuid": parent_uuid,
                "isSidechain": False,
                "timestamp": ts,
                "cwd": cwd,
                "sessionId": session_id,
                "userType": "external",
                "entrypoint": "cli",
                "version": version,
                "gitBranch": "HEAD",
            }
            if msg.role == "user":
                ev = {
                    "parentUuid": parent_uuid,
                    "isSidechain": False,
                    "promptId": str(uuid.uuid4()),
                    "type": "user",
                    "message": {"role": "user", "content": msg.content},
                    "uuid": ev_uuid,
                    "timestamp": ts,
                    "permissionMode": "default",
                    "userType": "external",
                    "entrypoint": "cli",
                    "cwd": cwd,
                    "sessionId": session_id,
                    "version": version,
                    "gitBranch": "HEAD",
                }
                if first_user_uuid is None:
                    first_user_uuid = ev_uuid
            else:
                ev = {
                    "parentUuid": parent_uuid,
                    "isSidechain": False,
                    "message": {
                        "model": "claude-sonnet-4-6",
                        "id": f"msg_{uuid.uuid4().hex[:24]}",
                        "type": "message",
                        "role": "assistant",
                        "content": [{"type": "text", "text": msg.content}],
                        "stop_reason": "end_turn",
                        "stop_sequence": None,
                        "stop_details": None,
                        "usage": {
                            "input_tokens": 0,
                            "output_tokens": 0,
                            "cache_creation_input_tokens": 0,
                            "cache_read_input_tokens": 0,
                        },
                        "diagnostics": None,
                    },
                    "requestId": f"req_{uuid.uuid4().hex[:24]}",
                    "type": "assistant",
                    "uuid": ev_uuid,
                    "timestamp": ts,
                    "userType": "external",
                    "entrypoint": "cli",
                    "cwd": cwd,
                    "sessionId": session_id,
                    "version": version,
                    "gitBranch": "HEAD",
                }
            events.append((ev, ev_uuid, ts))
            parent_uuid = ev_uuid

        with open(conv_file, "w", encoding="utf-8") as f:
            f.write(json.dumps({"type": "mode", "mode": "normal", "sessionId": session_id}) + "\n")
            f.write(json.dumps({"type": "permission-mode", "permissionMode": "default", "sessionId": session_id}) + "\n")

            first_ts = events[0][2] if events else _now()
            if first_user_uuid:
                snapshot = {
                    "type": "file-history-snapshot",
                    "messageId": first_user_uuid,
                    "snapshot": {
                        "messageId": first_user_uuid,
                        "trackedFileBackups": {},
                        "timestamp": first_ts,
                    },
                    "isSnapshotUpdate": False,
                }
                f.write(json.dumps(snapshot) + "\n")

            for ev, _, _ in events:
                f.write(json.dumps(ev) + "\n")

        result = subprocess.run(["claude", "--resume", session_id], cwd=cwd)
        sys.exit(result.returncode)
