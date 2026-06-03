import json
import subprocess
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

import yaml

from .base import AIProvider, Conversation, Message


def _now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _copilot_version() -> str:
    try:
        r = subprocess.run(["copilot", "--version"], capture_output=True, text=True, timeout=5)
        # "GitHub Copilot CLI 1.0.59." → "1.0.59"
        for part in r.stdout.strip().split():
            if part[0].isdigit():
                return part.rstrip(".")
    except Exception:
        pass
    return "1.0.0"


class CopilotProvider(AIProvider):
    name = "GitHub Copilot"

    def __init__(self):
        self.sessions_dir = Path.home() / ".copilot" / "session-state"

    def is_installed(self) -> bool:
        try:
            r = subprocess.run(["copilot", "--version"], capture_output=True, timeout=5)
            return r.returncode == 0
        except (FileNotFoundError, subprocess.TimeoutExpired):
            return False

    def list_conversations(self) -> List[Conversation]:
        convs = []
        if not self.sessions_dir.exists():
            return convs
        for session_dir in self.sessions_dir.iterdir():
            if not session_dir.is_dir():
                continue
            conv = self._parse(session_dir)
            if conv and conv.messages:
                convs.append(conv)
        convs.sort(key=lambda c: c.created_at, reverse=True)
        return convs

    def _parse(self, session_dir: Path) -> Optional[Conversation]:
        workspace_file = session_dir / "workspace.yaml"
        events_file = session_dir / "events.jsonl"
        if not workspace_file.exists() or not events_file.exists():
            return None

        try:
            with open(workspace_file, encoding="utf-8") as f:
                workspace = yaml.safe_load(f)
        except Exception:
            return None

        session_id = workspace.get("id", session_dir.name)
        cwd = workspace.get("cwd", "")
        raw_ts = workspace.get("created_at", "")
        created_at = raw_ts.isoformat() if hasattr(raw_ts, "isoformat") else str(raw_ts)
        title = workspace.get("name") or workspace.get("summary") or ""

        messages: List[Message] = []
        # track last interaction to pair user+assistant
        seen_interactions = set()

        try:
            with open(events_file, encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        ev = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    t = ev.get("type")
                    data = ev.get("data", {})
                    ts = ev.get("timestamp", "")

                    if t == "user.message":
                        content = data.get("content", "")
                        if content:
                            messages.append(Message(role="user", content=content, timestamp=ts))

                    elif t == "assistant.message":
                        # only keep final answers, skip intermediate commentary
                        if data.get("phase") != "final_answer":
                            continue
                        content = data.get("content", "")
                        if content:
                            messages.append(Message(role="assistant", content=content, timestamp=ts))
        except Exception:
            return None

        if not messages:
            return None

        if not title:
            title = messages[0].content[:70]

        return Conversation(
            id=session_id,
            title=title,
            messages=messages,
            source_ai=self.name,
            created_at=created_at or str(session_dir.stat().st_mtime),
            cwd=cwd,
        )

    def launch_with_conversation(self, conv: Conversation) -> None:
        session_id = str(uuid.uuid4())
        session_dir = self.sessions_dir / session_id
        session_dir.mkdir(parents=True, exist_ok=True)

        cwd = conv.cwd if conv.cwd and Path(conv.cwd).exists() else str(Path.home())
        now = _now()
        version = _copilot_version()

        workspace = {
            "id": session_id,
            "cwd": cwd,
            "user_named": False,
            "summary_count": 0,
            "created_at": now,
            "updated_at": now,
            "name": conv.title[:80],
            "summary": conv.title[:80],
        }
        with open(session_dir / "workspace.yaml", "w", encoding="utf-8") as f:
            yaml.dump(workspace, f, default_flow_style=False, allow_unicode=True)

        events_file = session_dir / "events.jsonl"
        start_id = str(uuid.uuid4())
        session_start = {
            "type": "session.start",
            "data": {
                "sessionId": session_id,
                "version": 1,
                "copilotVersion": version,
                "producer": "copilot-agent",
                "startTime": now,
                "context": {"cwd": cwd},
                "alreadyInUse": False,
                "remoteSteerable": False,
            },
            "id": start_id,
            "timestamp": now,
            "parentId": None,
        }

        parent_id = start_id
        with open(events_file, "w", encoding="utf-8") as f:
            f.write(json.dumps(session_start) + "\n")
            for msg in conv.messages:
                ev_id = str(uuid.uuid4())
                interaction_id = str(uuid.uuid4())
                ts = msg.timestamp or now
                if msg.role == "user":
                    ev = {
                        "type": "user.message",
                        "data": {
                            "content": msg.content,
                            "attachments": [],
                            "interactionId": interaction_id,
                        },
                        "id": ev_id,
                        "timestamp": ts,
                        "parentId": parent_id,
                    }
                else:
                    ev = {
                        "type": "assistant.message",
                        "data": {
                            "messageId": str(uuid.uuid4()),
                            "content": msg.content,
                            "toolRequests": [],
                            "interactionId": interaction_id,
                            "phase": "final_answer",
                        },
                        "id": ev_id,
                        "timestamp": ts,
                        "parentId": parent_id,
                    }
                f.write(json.dumps(ev) + "\n")
                parent_id = ev_id

        result = subprocess.run(["copilot", f"--resume={session_id}"])
        sys.exit(result.returncode)
