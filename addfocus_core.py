"""ADDfocus core logic — no UI code here.

Everything the Tkinter UI and the console mode share lives in this module so it
can be unit-tested without a display:

* paths and safe text-file reading (educational pages, acknowledgements)
* JournalStore  — Goals bullet journal entries ("quests"), one .txt per entry
* TaskStore     — Session To do list, persisted to tasks.json
* PomodoroCycle — 25 / 5 / 15 minute state machine with an injectable clock
* ProgressStore — focus XP; only ever increases
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import re
import tempfile
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

APP_DIR = Path(__file__).resolve().parent
APP_NAME = "ADDfocus"

# --------------------------------------------------------------------------
# Educational content (files are shipped unchanged from the original project)
# --------------------------------------------------------------------------
# key -> (original menu title, file name)
EDU_PAGES: Dict[str, Tuple[str, str]] = {
    "symptoms": ("Symptoms of ADHD", "ADHDsymp.txt"),
    "issues": ("Common issues with ADHD", "ADHDiss.txt"),
    "help": ("How to tackle ADHD", "ADHDhelp.txt"),
}
EDU_ORDER = ["symptoms", "issues", "help"]

# Verbatim from line 2 of ADHDhelp.txt (the original project's disclaimer).
# The UI pins this above every Learn-about-ADHD page; a test asserts it still
# matches the file word for word.
DISCLAIMER = (
    "Note : Use of this program is at your own discretion and does not act as "
    "a substitute for medical advice, diagnosis or treatment."
)

ACK_FILE = "acknowledgements.txt"


def read_text_file(path: Path) -> Tuple[bool, str]:
    """Read a text file verbatim. Returns (ok, text_or_error_message).

    Never raises: a missing or unreadable file becomes a friendly message so a
    screen can show it instead of crashing the app.
    """
    try:
        data = Path(path).read_bytes()
    except FileNotFoundError:
        return False, f"The file '{Path(path).name}' could not be found next to the app."
    except OSError as exc:
        return False, f"The file '{Path(path).name}' could not be opened ({exc.strerror or exc})."
    for enc in ("utf-8", "cp1252"):
        try:
            return True, data.decode(enc)
        except UnicodeDecodeError:
            continue
    return True, data.decode("latin-1")


def read_edu_page(key: str, app_dir: Path = APP_DIR) -> Tuple[bool, str]:
    _title, fname = EDU_PAGES[key]
    return read_text_file(app_dir / fname)


def read_acknowledgements(app_dir: Path = APP_DIR) -> Tuple[bool, str]:
    return read_text_file(app_dir / ACK_FILE)


# --------------------------------------------------------------------------
# Storage helpers
# --------------------------------------------------------------------------
class StorageError(Exception):
    """A user-facing storage problem (message is safe to show in the UI)."""


def default_data_dir() -> Path:
    """Where journals, tasks and XP are saved.

    Override with the ADDFOCUS_DATA_DIR environment variable; otherwise a
    'data' folder next to the app (keeps everything local and portable).
    """
    env = os.environ.get("ADDFOCUS_DATA_DIR")
    return Path(env).expanduser() if env else APP_DIR / "data"


def atomic_write_text(path: Path, text: str) -> None:
    """Write text so a crash mid-write never leaves a half-written file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".tmp-", suffix=path.suffix, dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as fh:
            fh.write(text)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _quarantine_corrupt(path: Path) -> Path:
    """Move an unreadable JSON file aside (never delete user data)."""
    stamp = _dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    dest = path.with_name(f"{path.name}.corrupt-{stamp}")
    n = 1
    while dest.exists():
        dest = path.with_name(f"{path.name}.corrupt-{stamp}-{n}")
        n += 1
    os.replace(path, dest)
    return dest


def _load_json(path: Path) -> Tuple[Optional[dict], Optional[str]]:
    """Returns (data, warning). Missing file -> (None, None)."""
    if not path.exists():
        return None, None
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        if not isinstance(data, dict):
            raise ValueError("top level is not an object")
        return data, None
    except (OSError, ValueError) as exc:
        try:
            moved = _quarantine_corrupt(path)
            return None, (f"{path.name} could not be read ({exc}). It was kept as "
                          f"'{moved.name}' and a fresh file was started.")
        except OSError as exc2:
            return None, f"{path.name} could not be read ({exc}) or moved aside ({exc2})."


# --------------------------------------------------------------------------
# Goals bullet journal  (shown in the UI as the Quest Journal)
# --------------------------------------------------------------------------
_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 _\-.']*$")
_WIN_RESERVED = {"con", "prn", "aux", "nul", *(f"com{i}" for i in range(1, 10)),
                 *(f"lpt{i}" for i in range(1, 10))}
MAX_NAME_LEN = 60


class JournalStore:
    """Journal entries stored as <data>/journals/<name>.txt.

    Names are validated so an entry can never point outside the journals
    folder (the original accepted raw paths and could delete app files).
    """

    SUFFIX = ".txt"

    def __init__(self, data_dir: Optional[Path] = None):
        self.dir = Path(data_dir or default_data_dir()) / "journals"

    # -- names -------------------------------------------------------------
    @staticmethod
    def validate_name(name: str) -> str:
        name = (name or "").strip()
        if not name:
            raise StorageError("Please type a name for the journal entry.")
        if len(name) > MAX_NAME_LEN:
            raise StorageError(f"Names can be at most {MAX_NAME_LEN} characters.")
        if ".." in name or name.endswith(".") or not _NAME_RE.match(name):
            raise StorageError("Use letters, numbers, spaces, - _ . or ' "
                               "(starting with a letter or number).")
        if name.split(".")[0].strip().lower() in _WIN_RESERVED:
            raise StorageError(f"'{name}' is a reserved name on Windows; please pick another.")
        return name

    def _path(self, name: str) -> Path:
        return self.dir / (name + self.SUFFIX)

    def _find(self, name: str) -> Optional[str]:
        """Existing entry matching name case-insensitively (safe on macOS/Windows)."""
        low = name.lower()
        for existing in self.list():
            if existing.lower() == low:
                return existing
        return None

    # -- queries -----------------------------------------------------------
    def list(self) -> List[str]:
        if not self.dir.is_dir():
            return []
        names = [p.name[: -len(self.SUFFIX)] for p in self.dir.iterdir()
                 if p.is_file() and p.name.endswith(self.SUFFIX) and not p.name.startswith(".")]
        return sorted(names, key=str.lower)

    def exists(self, name: str) -> bool:
        return self._find(name.strip()) is not None

    def read(self, name: str) -> str:
        name = self.validate_name(name)
        real = self._find(name)
        if real is None:
            raise StorageError(f"No journal entry called '{name}'.")
        try:
            return self._path(real).read_text(encoding="utf-8")
        except UnicodeDecodeError:
            return self._path(real).read_bytes().decode("latin-1")
        except OSError as exc:
            raise StorageError(f"Couldn't open '{name}': {exc.strerror or exc}") from exc

    # -- changes -----------------------------------------------------------
    def create(self, name: str, text: str = "") -> str:
        name = self.validate_name(name)
        if self._find(name):
            raise StorageError(f"A journal entry called '{name}' already exists.")
        self._write(name, text)
        return name

    def save(self, name: str, text: str) -> None:
        """Overwrite an entry's text (creates it if missing)."""
        name = self.validate_name(name)
        self._write(self._find(name) or name, text)

    def append(self, name: str, text: str) -> str:
        """Append text (console 'write' command keeps the original append behaviour)."""
        name = self.validate_name(name)
        real = self._find(name) or name
        old = self.read(real) if self._find(real) else ""
        if old and not old.endswith("\n"):
            old += "\n"
        self._write(real, old + text)
        return real

    def rename(self, old: str, new: str) -> str:
        old = self.validate_name(old)
        new = self.validate_name(new)
        real_old = self._find(old)
        if real_old is None:
            raise StorageError(f"No journal entry called '{old}'.")
        clash = self._find(new)
        if clash is not None and clash.lower() != real_old.lower():
            raise StorageError(f"A journal entry called '{new}' already exists.")
        if real_old == new:
            return new
        src, dst = self._path(real_old), self._path(new)
        try:
            if clash is not None:  # case-only change: go via a temp name
                tmp = self.dir / f".rename-{uuid.uuid4().hex}{self.SUFFIX}"
                os.replace(src, tmp)
                os.replace(tmp, dst)
            else:
                os.replace(src, dst)
        except OSError as exc:
            raise StorageError(f"Couldn't rename '{old}': {exc.strerror or exc}") from exc
        return new

    def delete(self, name: str) -> None:
        name = self.validate_name(name)
        real = self._find(name)
        if real is None:
            raise StorageError(f"No journal entry called '{name}'.")
        try:
            self._path(real).unlink()
        except OSError as exc:
            raise StorageError(f"Couldn't delete '{name}': {exc.strerror or exc}") from exc

    def _write(self, name: str, text: str) -> None:
        try:
            atomic_write_text(self._path(name), text)
        except OSError as exc:
            raise StorageError(f"Couldn't save '{name}': {exc.strerror or exc}") from exc


# --------------------------------------------------------------------------
# Session To do list  (shown in the UI as Objectives) — persisted
# --------------------------------------------------------------------------
MAX_TASK_LEN = 200


def parse_due_date(text: str) -> str:
    """'' or YYYY-MM-DD -> normalised string; raises StorageError otherwise."""
    text = (text or "").strip()
    if not text:
        return ""
    try:
        return _dt.date.fromisoformat(text).isoformat()
    except ValueError:
        raise StorageError("Due date should look like YYYY-MM-DD (for example "
                           f"{_dt.date.today().isoformat()}), or leave it blank.") from None


@dataclass
class Task:
    task: str
    due_date: str = ""
    completed: bool = False
    id: str = field(default_factory=lambda: uuid.uuid4().hex)
    created: str = field(default_factory=lambda: _dt.datetime.now().isoformat(timespec="seconds"))

    def due(self) -> Optional[_dt.date]:
        try:
            return _dt.date.fromisoformat(self.due_date) if self.due_date else None
        except ValueError:
            return None

    def is_past_due(self, today: Optional[_dt.date] = None) -> bool:
        d = self.due()
        return bool(d and not self.completed and d < (today or _dt.date.today()))


class TaskStore:
    FILE = "tasks.json"

    def __init__(self, data_dir: Optional[Path] = None):
        self.path = Path(data_dir or default_data_dir()) / self.FILE
        self.tasks: List[Task] = []
        self.load_warning: Optional[str] = None
        self.load()

    def load(self) -> None:
        data, warning = _load_json(self.path)
        self.load_warning = warning
        self.tasks = []
        skipped = 0
        for raw in (data or {}).get("tasks", []):
            try:
                t = Task(task=str(raw["task"]).strip()[:MAX_TASK_LEN],
                         due_date=str(raw.get("due_date", "") or ""),
                         completed=bool(raw.get("completed", False)),
                         id=str(raw.get("id") or uuid.uuid4().hex),
                         created=str(raw.get("created", "")))
                if t.task:
                    self.tasks.append(t)
                else:
                    skipped += 1
            except (KeyError, TypeError, AttributeError):
                skipped += 1
        if skipped:
            self.load_warning = ((self.load_warning + " ") if self.load_warning else "") + \
                f"{skipped} unreadable task(s) in {self.FILE} were skipped."

    def _save(self) -> None:
        payload = {"version": 1, "tasks": [t.__dict__ for t in self.tasks]}
        try:
            atomic_write_text(self.path, json.dumps(payload, indent=2, ensure_ascii=False))
        except OSError as exc:
            raise StorageError(f"Couldn't save the to-do list: {exc.strerror or exc}") from exc

    def _mutate(self, fn: Callable[[], object]):
        """Apply a change and save; roll back in memory if saving fails."""
        snapshot = [Task(**t.__dict__) for t in self.tasks]
        result = fn()
        try:
            self._save()
        except StorageError:
            self.tasks = snapshot
            raise
        return result

    def get(self, task_id: str) -> Task:
        for t in self.tasks:
            if t.id == task_id:
                return t
        raise StorageError("That task no longer exists.")

    def add(self, task: str, due_date: str = "") -> Task:
        task = (task or "").strip()
        if not task:
            raise StorageError("Please type a task first.")
        if len(task) > MAX_TASK_LEN:
            raise StorageError(f"Tasks can be at most {MAX_TASK_LEN} characters.")
        t = Task(task=task, due_date=parse_due_date(due_date))
        return self._mutate(lambda: (self.tasks.append(t), t)[1])

    def set_completed(self, task_id: str, completed: bool = True) -> Task:
        self.get(task_id)  # raises if missing

        def change():
            t = self.get(task_id)
            t.completed = completed
            return t
        return self._mutate(change)

    def remove(self, task_id: str) -> Task:
        t = self.get(task_id)
        return self._mutate(lambda: (self.tasks.remove(self.get(task_id)), t)[1])

    def by_index(self, index_1based: int) -> Task:
        """Console helper: 1-based index; 0 or negatives are rejected (the
        original silently used Python's tasks[-1])."""
        if index_1based < 1 or index_1based > len(self.tasks):
            raise StorageError(f"Invalid task index: {index_1based}")
        return self.tasks[index_1based - 1]

    def progress(self) -> Tuple[int, int]:
        return sum(t.completed for t in self.tasks), len(self.tasks)

    def sorted_for_display(self) -> List[Task]:
        far = _dt.date.max
        return sorted(self.tasks, key=lambda t: (t.completed, t.due() or far, t.created))

    def next_objective(self) -> Optional[Task]:
        open_ = [t for t in self.sorted_for_display() if not t.completed]
        return open_[0] if open_ else None


# --------------------------------------------------------------------------
# Pomodoro Timer
# --------------------------------------------------------------------------
WORK_T = 25 * 60
SHORT_T = 5 * 60
LONG_T = 15 * 60
LONG_BREAK_EVERY = 4

FOCUS, SHORT_BREAK, LONG_BREAK = "focus", "short_break", "long_break"
PHASE_LABELS = {FOCUS: "Focus", SHORT_BREAK: "Short break", LONG_BREAK: "Long break"}
PHASE_LENGTH = {FOCUS: WORK_T, SHORT_BREAK: SHORT_T, LONG_BREAK: LONG_T}


@dataclass
class Transition:
    finished: str          # phase that just completed naturally
    next_phase: str
    focus_completed: bool  # True only when a focus session ran to 00:00
    title: str             # original messagebox wording
    message: str


class PomodoroCycle:
    """Wall-clock based so it cannot drift or double-count.

    `clock` returns seconds (time.monotonic by default) and can be faked in
    tests. A phase only completes through poll() reaching zero; stop() and
    reset() never complete a phase (so they can never award or remove XP).
    """

    def __init__(self, clock: Optional[Callable[[], float]] = None,
                 lengths: Optional[Dict[str, int]] = None):
        import time
        self.clock = clock or time.monotonic
        self.lengths = dict(PHASE_LENGTH, **(lengths or {}))
        self.phase = FOCUS
        self.completed_focus = 0          # this run; drives the long-break cadence
        self._remaining = float(self.lengths[FOCUS])
        self._started_at: Optional[float] = None

    @property
    def running(self) -> bool:
        return self._started_at is not None

    def remaining(self) -> float:
        if self._started_at is None:
            return max(0.0, self._remaining)
        return max(0.0, self._remaining - (self.clock() - self._started_at))

    def display(self) -> str:
        secs = int(-(-self.remaining() // 1))  # ceil: show 25:00 until a full second passes
        m, s = divmod(secs, 60)
        return f"{m:02d}:{s:02d}"

    def start(self) -> None:
        if self._started_at is None:     # idempotent: a second Start can't add a second loop
            self._started_at = self.clock()

    def stop(self) -> None:
        if self._started_at is not None:
            self._remaining = self.remaining()
            self._started_at = None

    def reset(self) -> None:
        """Restart the current phase from full length (paused)."""
        self._started_at = None
        self._remaining = float(self.lengths[self.phase])

    def sessions_until_long_break(self) -> int:
        return LONG_BREAK_EVERY - (self.completed_focus % LONG_BREAK_EVERY)

    def poll(self) -> Optional[Transition]:
        """Call regularly. Returns a Transition when the phase ends naturally.

        After a transition the timer is paused on the next phase; the UI shows
        the original message and then calls start() (the original app also
        continued only once the message box was dismissed).
        """
        if self._started_at is None or self.remaining() > 0:
            return None
        finished = self.phase
        self._started_at = None
        if finished == FOCUS:
            self.completed_focus += 1
            long_ = self.completed_focus % LONG_BREAK_EVERY == 0
            nxt = LONG_BREAK if long_ else SHORT_BREAK
            title = "Great job!" if long_ else "Good job!"
            msg = ("Take a long break and rest your mind." if long_
                   else "Take a short break and stretch your legs!")
            tr = Transition(finished, nxt, True, title, msg)
        else:
            nxt = FOCUS
            tr = Transition(finished, nxt, False, "Work Time", "Get back to work!")
        self.phase = nxt
        self._remaining = float(self.lengths[nxt])
        return tr


# --------------------------------------------------------------------------
# Focus XP — earned only from naturally completed focus sessions
# --------------------------------------------------------------------------
XP_PER_FOCUS_SESSION = 25     # one XP per focus minute
XP_PER_LEVEL = 100            # i.e. a new level every 4 focus sessions


class ProgressStore:
    FILE = "progress.json"

    def __init__(self, data_dir: Optional[Path] = None):
        self.path = Path(data_dir or default_data_dir()) / self.FILE
        self.xp = 0
        self.focus_sessions = 0
        self.by_day: Dict[str, int] = {}
        self.load_warning: Optional[str] = None
        self.load()

    def load(self) -> None:
        data, self.load_warning = _load_json(self.path)
        data = data or {}
        try:
            self.xp = max(0, int(data.get("xp", 0)))
            self.focus_sessions = max(0, int(data.get("focus_sessions", 0)))
            self.by_day = {str(k): max(0, int(v)) for k, v in dict(data.get("by_day", {})).items()}
        except (TypeError, ValueError):
            self.xp, self.focus_sessions, self.by_day = 0, 0, {}
            self.load_warning = f"{self.FILE} had unexpected values; XP display restarted."

    def award_focus_session(self, today: Optional[_dt.date] = None) -> int:
        """Add XP for one completed focus session. Returns XP gained.

        There is deliberately no method that removes XP.
        """
        day = (today or _dt.date.today()).isoformat()
        self.xp += XP_PER_FOCUS_SESSION
        self.focus_sessions += 1
        self.by_day[day] = self.by_day.get(day, 0) + 1
        payload = {"version": 1, "xp": self.xp, "focus_sessions": self.focus_sessions,
                   "by_day": self.by_day}
        try:
            atomic_write_text(self.path, json.dumps(payload, indent=2))
        except OSError as exc:
            # XP stays in memory for this run; the UI reports the save problem.
            raise StorageError(f"XP earned, but couldn't be saved: {exc.strerror or exc}") from exc
        return XP_PER_FOCUS_SESSION

    @property
    def level(self) -> int:
        return 1 + self.xp // XP_PER_LEVEL

    @property
    def xp_into_level(self) -> int:
        return self.xp % XP_PER_LEVEL

    def today_count(self, today: Optional[_dt.date] = None) -> int:
        return self.by_day.get((today or _dt.date.today()).isoformat(), 0)

    def encouragement(self, today: Optional[_dt.date] = None) -> str:
        n = self.today_count(today)
        if n == 0:
            return "Every focus block counts. Start one whenever you're ready."
        if n == 1:
            return "1 focus block today. Nice start!"
        return f"{n} focus blocks today. Nice going!"
