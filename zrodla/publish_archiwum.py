"""Publikacja na GitHub Pages: git add + commit + push w katalogu repo."""
from __future__ import annotations

import datetime
import subprocess
from pathlib import Path


class BladGit(RuntimeError):
    pass


def _git(repo: Path, *args: str) -> str:
    try:
        r = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=120)
    except FileNotFoundError:
        raise BladGit("Nie znaleziono programu git w PATH.")
    except subprocess.TimeoutExpired:
        raise BladGit(f"git {' '.join(args)}: przekroczono czas (120 s).")
    if r.returncode != 0:
        raise BladGit(f"git {' '.join(args)}\n{r.stdout}{r.stderr}".strip())
    return (r.stdout + r.stderr).strip()


def jest_repo(repo: Path | str) -> bool:
    try:
        _git(Path(repo), "rev-parse", "--is-inside-work-tree")
        return True
    except BladGit:
        return False


def publikuj(repo: Path | str, pliki: list[Path | str], komunikat: str = "") -> str:
    """Zwraca log z operacji. Gdy nie ma zmian — informuje, nie commituje."""
    repo = Path(repo)
    log = []
    rel = [str(Path(p).resolve().relative_to(repo.resolve())) for p in pliki]
    log.append(_git(repo, "add", "--", *rel) or f"add: {', '.join(rel)}")
    status = _git(repo, "status", "--porcelain", "--", *rel)
    if not status:
        return "\n".join(log + ["Brak zmian do publikacji."])
    msg = komunikat.strip() or f"lista {datetime.date.today().isoformat()}"
    log.append(_git(repo, "commit", "-m", msg))
    log.append(_git(repo, "push"))
    return "\n".join(log)
