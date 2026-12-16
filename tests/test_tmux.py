"""Exercise generated menus on an isolated server, including terminal output."""

import fcntl
import os
import pty
import re
import select
import shutil
import struct
import subprocess
import sys
import tempfile
import termios
import time
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "plugin"))

import build  # noqa: E402


class TmuxTest(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="wk-")
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name)
        self.socket = str(self.path / "socket")
        self.tmux = [os.environ.get("TMUX_BIN", "tmux"), "-S", self.socket]
        self.env = dict(os.environ, TERM="xterm-256color")
        self.env.pop("TMUX", None)
        self.env.pop("TMUX_PANE", None)
        self.run_tmux("-f", "/dev/null", "new-session", "-d", "-s", "test",
                      "-x", "120", "-y", "40", "sleep 60")
        self.addCleanup(self.stop_server)
        self.run_tmux("set-option", "-g", "status-position", "top")
        self.run_tmux("set-option", "-g", "status-interval", "0")

    def run_tmux(self, *args):
        return subprocess.run(self.tmux + list(args), env=self.env, check=True,
                              capture_output=True, text=True, timeout=5).stdout

    def stop_server(self):
        subprocess.run(self.tmux + ["kill-server"], env=self.env,
                       capture_output=True, timeout=5)

    def load_example(self):
        output = self.path / "init.tmux"
        subprocess.run([sys.executable, str(ROOT / "plugin/build.py"),
                        str(ROOT / "config.example.yaml"), str(output)],
                       check=True, capture_output=True, timeout=5)
        self.run_tmux("source-file", str(output))

    def test_example_bindings_and_deferred_macro(self):
        self.load_example()
        for table, key in [("root", "C-Space"), ("prefix", "Space")]:
            bindings = self.run_tmux("list-keys", "-T", table)
            self.assertRegex(bindings, r"(?m)^bind-key\s+-T " + table +
                             r"\s+" + key + r"\s+display-menu\b")
        aliases = self.run_tmux("show-options", "-gqv", "command-alias")
        self.assertIn('restart-pane=display "#{log_info} Restarting pane" ; '
                      'respawnp -k -c #{pane_current_path}', aliases)

    def plugin_fixture(self):
        plugin = self.path / "plugin"
        plugin.mkdir()
        for name in ["plugin.sh.tmux", "config.example.yaml", "plugin/build.py",
                     "plugin/init.example.tmux"]:
            shutil.copy2(str(ROOT / name), str(self.path / name))
        shutil.copy2(str(ROOT / "config.example.yaml"), str(self.path / "config.yaml"))
        output = plugin / "init.tmux"
        output.write_text("# Previously generated configuration\n")
        now = time.time()
        os.utime(str(self.path / "config.yaml"), (now - 20, now - 20))
        os.utime(str(output), (now - 10, now - 10))
        os.utime(str(plugin / "build.py"), (now, now))
        env = dict(self.env, TMUX=self.socket + ",0,0")
        # Keep fixture builds on the same interpreter as the test suite.
        (self.path / "python3").symlink_to(sys.executable)
        (self.path / "tmux").symlink_to(Path(shutil.which(self.tmux[0])).resolve())
        env["PATH"] = str(self.path) + os.pathsep + env.get("PATH", "")
        return output, env

    def test_plugin_update_rebuilds_unchanged_config(self):
        output, env = self.plugin_fixture()
        subprocess.run(["sh", str(self.path / "plugin.sh.tmux")], env=env,
                       check=True, capture_output=True, timeout=5)
        self.assertIn("display-menu", output.read_text())
        self.assertIn("display-menu", self.run_tmux("list-keys", "-T", "root"))

    def test_reload_retires_only_owned_bindings(self):
        output, env = self.plugin_fixture()
        command = ["sh", str(self.path / "plugin.sh.tmux")]
        subprocess.run(command, env=env, check=True, capture_output=True, timeout=5)
        self.run_tmux("bind-key", "-T", "prefix", "Space", "display-message", "custom")
        config = self.path / "config.yaml"
        config.write_text(config.read_text().replace("  root_table: C-Space", "")
                          .replace("prefix_table: Space", "prefix_table: F8"))
        os.utime(output, (1, 1))
        subprocess.run(command, env=env, check=True, capture_output=True, timeout=5)
        self.assertNotIn("C-Space", self.run_tmux("list-keys", "-T", "root"))
        self.assertIn("custom", self.run_tmux("list-keys", "-T", "prefix", "Space"))
        self.assertIn("display-menu", self.run_tmux("list-keys", "-T", "prefix", "F8"))

    def test_failed_reload_keeps_existing_shortcut(self):
        output, env = self.plugin_fixture()
        command = ["sh", str(self.path / "plugin.sh.tmux")]
        subprocess.run(command, env=env, check=True, capture_output=True, timeout=5)
        original = self.run_tmux("list-keys", "-T", "root", "C-Space")
        output.write_text("unknown-which-key-command\\n")
        self.run_tmux("set-option", "-g", "@tmux-which-key-disable-autobuild", "1")
        result = subprocess.run(command, env=env, capture_output=True, timeout=5)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(original, self.run_tmux("list-keys", "-T", "root", "C-Space"))

    def test_failed_first_build_retries(self):
        output, env = self.plugin_fixture()
        output.unlink()
        (self.path / "config.yaml").write_text("items: [\n")
        for _ in range(2):
            result = subprocess.run(["sh", str(self.path / "plugin.sh.tmux")], env=env,
                                    capture_output=True, timeout=5)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(output.exists())

    def test_failed_rebuild_does_not_load_stale_config(self):
        output, env = self.plugin_fixture()
        stale = "set -g @stale-config-loaded yes\n"
        output.write_text(stale)
        (self.path / "config.yaml").write_text("items: [\n")
        os.utime(str(output), (1, 1))
        result = subprocess.run(["sh", str(self.path / "plugin.sh.tmux")], env=env,
                                capture_output=True, text=True, timeout=5)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Config error", result.stderr)
        self.assertEqual(output.read_text(), stale)
        self.assertEqual(self.run_tmux("show-options", "-gqv", "@stale-config-loaded"), "")

    def read_terminal(self, seconds):
        deadline = time.monotonic() + seconds
        output = bytearray()
        while time.monotonic() < deadline:
            ready, _, _ = select.select([self.master], [], [],
                                        max(0, deadline - time.monotonic()))
            if ready:
                try:
                    output.extend(os.read(self.master, 65536))
                except OSError:
                    break
        return bytes(output)

    def wait_for_text(self, text):
        output = bytearray()
        deadline = time.monotonic() + 5
        while text not in output and time.monotonic() < deadline:
            output.extend(self.read_terminal(0.1))
        output.extend(self.read_terminal(0.1))
        self.assertIn(text, output, "Attached client did not render expected menu text")
        return bytes(output)

    def close_terminal(self):
        os.close(self.master)
        # Killing only our private server also lets the attached client exit.
        self.stop_server()
        os.waitpid(self.child, 0)

    def test_attached_menu_navigation_and_redraw(self):
        # A small fixture avoids coupling navigation checks to example menu edits.
        config = build.Config(
            command_alias_start_index=200,
            keybindings={"root_table": "C-Space", "prefix_table": "Space"},
            items=[{"name": "Open submenu", "key": "s", "menu": [
                {"name": "Repeat action", "key": "r", "transient": True,
                 "command": "set -g @repeat-action-ran yes"},
            ]}],
        )
        output = self.path / "init.tmux"
        output.write_text(str(config))
        self.run_tmux("source-file", str(output))
        version = self.run_tmux("display-message", "-p", "#{version}").strip()
        numbers = re.match(r"(\d+)\.(\d+)", version)
        sync_supported = numbers and tuple(map(int, numbers.groups())) >= (3, 7)
        if sync_supported:
            self.run_tmux("set-option", "-as", "terminal-features", ",xterm*:sync")

        self.child, self.master = pty.fork()
        if self.child == 0:
            os.execvpe(self.tmux[0], self.tmux + ["-u", "attach-session", "-t", "test"], self.env)
        self.addCleanup(self.close_terminal)
        fcntl.ioctl(self.master, termios.TIOCSWINSZ, struct.pack("HHHH", 40, 120, 0, 0))
        self.wait_for_text(b"test")
        os.write(self.master, b"\x00")
        self.wait_for_text(b"Open submenu")
        self.assertEqual(self.read_terminal(0.3), b"", "Idle menu unexpectedly redraws")

        for key in [b"s", b"r"]:
            os.write(self.master, key)
            frame = self.wait_for_text(b"Repeat action")
            self.assertNotRegex(frame, rb"\x1b\[(?:2)?J", "Menu transition clears the screen")
            if sync_supported:
                self.assertEqual(frame.count(b"\x1b[?2026h"), 1, "Transition should use one frame")
                self.assertEqual(frame.count(b"\x1b[?2026l"), 1, "Frame must be committed")
        self.assertEqual(self.run_tmux("show-options", "-gqv", "@repeat-action-ran").strip(), "yes")

        # Status changes must leave the menu present and frames balanced.
        self.run_tmux("set-option", "-g", "status-right", "updated status")
        frame = self.wait_for_text(b"updated status")
        if sync_supported:
            self.assertEqual(frame.count(b"\x1b[?2026h"), frame.count(b"\x1b[?2026l"))
        os.write(self.master, b"r")
        self.wait_for_text(b"Repeat action")
        os.write(self.master, b"\x03")
        self.read_terminal(0.2)
        os.write(self.master, b"\x00")
        self.wait_for_text(b"Open submenu")


if __name__ == "__main__":
    unittest.main()
