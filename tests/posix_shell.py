"""Resolve a native POSIX shell usable with host PATH and project paths."""
import os
import shutil
from pathlib import Path


def is_wsl_launcher(path):
    """Return True if path points to the Windows WSL bash.exe launcher."""
    if os.name != "nt":
        return False
    resolved = Path(path).resolve()
    system_root = Path(os.environ.get("SystemRoot", r"C:\Windows")).resolve()
    return (
        resolved.name.lower() == "bash.exe"
        and resolved.parent.name.lower() in {"system32", "sysnative", "syswow64"}
        and resolved.parent.parent == system_root
    )


def find_posix_shell():
    """Find a native POSIX shell, preferring Git Bash over WSL on Windows."""
    sh = shutil.which("sh")
    if sh and not is_wsl_launcher(sh):
        return sh

    if os.name == "nt":
        git_roots = []
        git = shutil.which("git")
        if git:
            git_roots.extend(p for p in Path(git).resolve().parents[:3] if len(p.parts) > 1)
        for env_var, suffix in (
            ("ProgramFiles", "Git"),
            ("ProgramFiles(x86)", "Git"),
            ("LocalAppData", os.path.join("Programs", "Git")),
        ):
            base = os.environ.get(env_var)
            if base:
                git_roots.append(Path(base) / suffix)
        for root in git_roots:
            for rel in (("bin", "sh.exe"), ("usr", "bin", "sh.exe"), ("bin", "bash.exe"), ("usr", "bin", "bash.exe")):
                candidate = root.joinpath(*rel)
                if candidate.is_file():
                    return str(candidate)

    bash = shutil.which("bash")
    if bash and not is_wsl_launcher(bash):
        return bash
    return None
