"""File tools and the execution loop for a disposable, trusted Python workspace."""
from pathlib import Path
import os
import subprocess
import sys


def build_tools(workspace: Path):
    base = workspace.resolve(strict=True)

    def resolve(path: str) -> Path:
        target = (base / path).resolve()
        if Path(path).is_absolute() or not target.is_relative_to(base):
            raise ValueError("Expected a path relative to the project")
        return target

    def project_sources() -> dict:
        """Read Python modules below src in stable order, up to 36,000 characters."""
        files = {}
        remaining = 36_000
        for entry in sorted(resolve("src").rglob("*.py")):
            if remaining <= 0:
                break
            name = entry.relative_to(base).as_posix()
            try:
                with resolve(name).open(encoding="utf-8") as source:
                    text = source.read(remaining)
            except (OSError, ValueError):
                continue
            files[name] = text
            remaining -= len(text)
        return {"files": files}

    def read_file(path: str) -> dict:
        """Read one UTF-8 file using its relative path."""
        try:
            return {"result": resolve(path).read_text(encoding="utf-8")}
        except (OSError, ValueError) as exc:
            return {"result": f"Error: {exc}"}

    def write_file(path: str, contents: str) -> dict:
        """Write a UTF-8 file at a path relative to the working project."""
        try:
            target = resolve(path)
            target.parent.mkdir(parents=True, exist_ok=True)
            size = target.write_text(contents, encoding="utf-8")
            return {"result": f"Wrote {size} characters to {path}"}
        except (OSError, ValueError) as exc:
            return {"result": f"Error: {exc}"}

    def run_python(code: str = "", path: str = "", args: list[str] | None = None,
                   stdin: str = "") -> dict:
        """Run either a Python test snippet or a project script with CLI arguments and input."""
        if bool(code) == bool(path):
            return {"error": "Choose exactly one of code or path"}
        try:
            target = ["-c", code] if code else [str(resolve(path))]
            env = {"PYTHONPATH": os.pathsep.join([str(base), str(resolve("src"))]),
                   "PYTHONDONTWRITEBYTECODE": "1", "PYTHONNOUSERSITE": "1",
                   "PATH": os.defpath, "LANG": "C.UTF-8", "HOME": str(base)}
            proc = subprocess.run([sys.executable, *target, *(args or [])], cwd=base,
                                  env=env, input=stdin, text=True, capture_output=True,
                                  timeout=5, check=False)
            return {"exit_code": proc.returncode, "stdout": proc.stdout[:5000],
                    "stderr": proc.stderr[-5000:]}
        except subprocess.TimeoutExpired:
            return {"exit_code": 124, "stdout": "", "stderr": "Timed out after five seconds"}
        except (OSError, ValueError) as exc:
            return {"exit_code": 1, "stdout": "", "stderr": str(exc)}

    return [project_sources, read_file, write_file, run_python]
