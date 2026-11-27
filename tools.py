import subprocess
import sys
from pathlib import Path

SANDBOX = Path(__file__).parent.joinpath("sandbox").resolve()


def _safe_path(path: str) -> Path:
    """Pretvori putanju u apsolutnu i proveri da je unutar sandbox-a."""
    full = (SANDBOX / path).resolve()
    if not full.is_relative_to(SANDBOX):
        raise ValueError(f"Putanja van sandbox-a nije dozvoljena: {path}")
    return full


def list_files() -> str:
    files = [str(p.relative_to(SANDBOX)) for p in SANDBOX.rglob("*.py")]
    return "\n".join(files) or "(nema fajlova)"


def read_file(path: str) -> str:
    return _safe_path(path).read_text(encoding="utf-8")


# def write_file(path: str, content: str) -> str:
#     _safe_path(path).write_text(content, encoding="utf-8")
#     return f"Upisano {len(content)} karaktera u {path}"

def write_file(path: str, content: str) -> str:
    full = _safe_path(path)
    if full.name.startswith("test_"):
        raise ValueError("Menjanje test fajlova nije dozvoljeno.")
    full.write_text(content, encoding="utf-8")
    return f"Upisano {len(content)} karaktera u {path}"


def run_tests() -> str:
    result = subprocess.run(
        [sys.executable, "-m", "pytest", str(SANDBOX), "-q"],
        capture_output=True, text=True, timeout=60,
    )
    return (result.stdout + result.stderr)[-3000:]  # skrati dugačak izlaz

def set_sandbox(path) -> None:
    """Izaberi folder scenarija nad kojim alati rade."""
    global SANDBOX
    SANDBOX = Path(path).resolve()

TOOLS = {
    "list_files": list_files,
    "read_file": read_file,
    "write_file": write_file,
    "run_tests": run_tests,
}