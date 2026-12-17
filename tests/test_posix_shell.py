"""Tests for native POSIX shell resolution across platforms."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

try:
    import posix_shell
except ImportError:
    from tests import posix_shell


class PosixShellTests(unittest.TestCase):
    def test_prefers_git_bash_over_wsl_launcher_on_windows(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            win = root / "Windows"
            sys32 = win / "System32"
            sys32.mkdir(parents=True)
            wsl_bash = sys32 / "bash.exe"
            wsl_bash.write_text("", encoding="utf-8")

            git_root = root / "Git"
            (git_root / "cmd").mkdir(parents=True)
            (git_root / "bin").mkdir(parents=True)
            git_exe = git_root / "cmd" / "git.exe"
            git_sh = git_root / "bin" / "sh.exe"
            git_exe.write_text("", encoding="utf-8")
            git_sh.write_text("", encoding="utf-8")

            def fake_which(cmd):
                return {"sh": None, "bash": str(wsl_bash), "git": str(git_exe)}.get(cmd)

            with (
                mock.patch.object(posix_shell.os, "name", "nt"),
                mock.patch.dict(os.environ, {"SystemRoot": str(win)}, clear=True),
                mock.patch.object(posix_shell.shutil, "which", side_effect=fake_which),
            ):
                self.assertTrue(posix_shell.is_wsl_launcher(str(wsl_bash)))
                self.assertEqual(Path(posix_shell.find_posix_shell()), git_sh)

    def test_returns_none_when_only_wsl_bash_exists_on_windows(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            win = root / "Windows"
            sys32 = win / "System32"
            sys32.mkdir(parents=True)
            wsl_bash = sys32 / "bash.exe"
            wsl_bash.write_text("", encoding="utf-8")

            with (
                mock.patch.object(posix_shell.os, "name", "nt"),
                mock.patch.dict(os.environ, {"SystemRoot": str(win)}, clear=True),
                mock.patch.object(
                    posix_shell.shutil, "which", side_effect=lambda c: str(wsl_bash) if c == "bash" else None
                ),
            ):
                self.assertIsNone(posix_shell.find_posix_shell())

    def test_uses_non_wsl_bash_when_sh_is_absent(self):
        with tempfile.TemporaryDirectory() as tmp:
            custom_bash = Path(tmp) / "msys" / "bash.exe"
            custom_bash.parent.mkdir(parents=True)
            custom_bash.write_text("", encoding="utf-8")

            with (
                mock.patch.object(posix_shell.os, "name", "nt"),
                mock.patch.dict(os.environ, {"SystemRoot": str(Path(tmp) / "Windows")}, clear=True),
                mock.patch.object(
                    posix_shell.shutil, "which", side_effect=lambda c: str(custom_bash) if c == "bash" else None
                ),
            ):
                self.assertEqual(Path(posix_shell.find_posix_shell()), custom_bash)


if __name__ == "__main__":
    unittest.main()
