# Delegate

Transfer a conversation session from one AI CLI to another — natively, using each tool's own resume mechanism.

<img width="959" height="572" alt="image" src="https://github.com/user-attachments/assets/11db915f-22ad-4f95-bb4e-e8f0d526229d" />


## How it works

Delegate reads the conversation history from all other installed AIs, lets you pick one, and writes it in the destination AI's native session format, then launches the destination with `--resume`. The destination AI opens as if the conversation happened there from the start.

**Supported AIs:**
- Claude Code (`claude`)
- GitHub Copilot CLI (`copilot`)

## Platform support

| Platform | Status |
|----------|--------|
| Windows | Fully supported |
| Linux | Limited — conversation transfer is partially working; some session formats may not be detected correctly |
| macOS | Limited — same caveats as Linux |

## Install

Clone or download this repo, then run the setup script for your platform from the repo root:

| Script | OS / Shell | How to run |
|--------|-----------|------------|
| `setup/setup_.sh` | Linux, macOS, Windows (Git Bash / WSL) | `sh setup/setup_.sh` |
| `setup/setup_ps.ps1` | Windows, Linux, macOS — PowerShell (`pwsh` or `powershell`) | `.\setup\setup_ps.ps1` |
| `setup/setup_cmd.bat` | Windows — Command Prompt (`cmd`) | `setup\setup_cmd.bat` |

All three scripts do the same thing:
1. Find a Python 3.9+ interpreter on your machine
2. Run `pip install -e .` from the repo root, which registers the `delegate` command in your PATH and keeps the source editable (changes to the code take effect immediately, no reinstall needed)

Python 3.9+ is required. After install, `delegate` is available as a command in any terminal.

## Usage

Run from any terminal:

```
delegate
```

**Flow:**

```
Detecting installed AIs...
+-------------- Delegate ---------------+
| Claude Code (ok)   GitHub Copilot (ok) |
+----------------------------------------+

? Which AI do you want to use?
  > Claude Code
    GitHub Copilot

? Select conversation:
  > [GitHub Copilot]  2026-06-02  onde guardas os teus historicos
    [GitHub Copilot]  2026-05-04  Fix Dark Mode Styling
    ...
```

Use arrow keys to navigate, Enter to select, Esc or Ctrl+C to quit. The destination AI opens interactively with the full conversation loaded.

**Notes:**
- Run from a terminal that supports Unicode (Windows Terminal recommended) for correct display of accented characters in titles.
- If the original working directory no longer exists, the session is placed in your home directory.
- Conversations from all non-destination AIs are merged and shown together, sorted by date.

## Session storage locations

| AI | Conversations |
|----|--------------|
| Claude Code | `~/.claude/projects/<cwd>/` — one `.jsonl` per session |
| GitHub Copilot | `~/.copilot/session-state/<uuid>/` — `workspace.yaml` + `events.jsonl` |

## Adding a new AI

Create a new file in `delegate/providers/` implementing the `AIProvider` interface from `base.py`.
