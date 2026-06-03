from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List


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


class AIProvider(ABC):
    name: str

    @abstractmethod
    def is_installed(self) -> bool: ...

    @abstractmethod
    def list_conversations(self) -> List[Conversation]: ...

    @abstractmethod
    def launch_with_conversation(self, conv: Conversation) -> None: ...
