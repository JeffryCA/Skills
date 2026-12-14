# /// script
# requires-python = ">=3.10"
# dependencies = ["pexpect>=4.9,<5", "pyotp>=2.9,<3"]
# ///
"""Run on macOS with uv run tests/test_vpn.py. Uses a temporary home and fake Cisco client."""

import tempfile
import unittest
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
from pathlib import Path
from unittest.mock import patch

script = Path(__file__).resolve().parents[1] / "cisco-vpn/scripts/cisco-vpn"
vpn = module_from_spec(spec_from_loader("vpn", SourceFileLoader("vpn", str(script))))
vpn.__spec__.loader.exec_module(vpn)


class TestVPN(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.fake = self.root / "vpn"
        self.done = self.root / "done"
        for target, attr, result in [
            (vpn, "cli", str(self.fake)),
            (vpn, "terminal", None),
            (Path, "home", self.root),
        ]:
            mock = patch.object(target, attr, return_value=result)
            mock.start()
            self.addCleanup(mock.stop)
        self.path = vpn.save("work", "vpn.example", "", "user", "pw", None)

    def client(self, body):
        self.fake.write_text(
            "#!/usr/bin/env python3\n"
            + body
            + "\n"
            + f"open({str(self.done)!r}, 'w').close()\n"
        )
        self.fake.chmod(0o700)

    def test_discovery(self):
        (self.root / ".anyconnect").write_text(
            "<prefs><DefaultHostName>b</DefaultHostName></prefs>"
        )
        with patch.object(vpn, "query", return_value="  > a\n  > b\n  > b\n"):
            self.assertEqual(vpn.discover(), ["b", "a"])

    def test_setup(self):
        self.path.unlink()
        with (
            patch.object(vpn, "discover", return_value=["vpn.example"]),
            patch("builtins.input", side_effect=["1", "1", "2", "work", "user"]),
            patch.object(vpn.getpass, "getpass", side_effect=["pw", "pw"]),
        ):
            vpn.setup()
        self.assertEqual(vpn.load(self.path), ("vpn.example", "", "user", "pw", None))
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.path.parent.stat().st_mode & 0o777, 0o700)

    def test_forget(self):
        key = vpn.pyotp.random_base32()
        other = vpn.save("other", "vpn.example", "Group", "example", "dummy", key)
        self.assertEqual(vpn.load(other)[-1], key)
        vpn.main("forget", "work")
        self.assertFalse(self.path.exists())
        self.assertTrue(other.exists())

    def test_cisco_notice(self):
        host = "vpn.example (IPsec)"
        for suffix in ("", "."):
            output = f">> state: Unknown\n>> state: Connected\n>> notice: Connected to {host}{suffix}\r\n"
            with patch.object(vpn, "query", return_value=output):
                self.assertEqual(vpn.state(), ("Connected", host))

    def test_rwth_choices(self):
        for protocol in ("IPsec", "SSLVPN"):
            host = f"vpn.rwth-aachen.de ({protocol})"
            for number, group in [
                ("1", "RWTH-VPN (Split Tunnel)"),
                ("2", "RWTH-VPN (Full Tunnel)"),
                ("4", ""),
            ]:
                with (
                    patch.object(vpn, "discover", return_value=[host]),
                    patch("builtins.input", side_effect=["1", number]),
                ):
                    self.assertEqual(vpn.destination(), (host, group))

    def test_back_and_custom_group(self):
        with (
            patch.object(vpn, "discover", return_value=["vpn.example"]),
            patch("builtins.input", side_effect=["1", "b", "1", "2", "Staff"]),
        ):
            self.assertEqual(vpn.destination(), ("vpn.example", "Staff"))

    def test_verification_choices(self):
        key = vpn.pyotp.random_base32()
        with (
            patch("builtins.input", side_effect=["1", "1", "2", "b"]),
            patch.object(
                vpn.getpass, "getpass", side_effect=["", key, vpn.pyotp.TOTP(key).now()]
            ),
        ):
            self.assertEqual(vpn.verification(), key)
            self.assertIsNone(vpn.verification())
            self.assertIs(vpn.verification(), False)

    def test_automatic(self):
        key = vpn.pyotp.random_base32()
        self.client(f"""
print('1) Other\\n3) Staff (Split)')
assert input('Group: [1] ') == '3'
assert input('Username: [old] ') == 'user'
assert input('Password: ') == 'pw'
assert input('Second Password: ') == '{vpn.pyotp.TOTP(key).at(100)}'
""")
        with (
            patch.object(vpn.time, "time", return_value=100),
            patch.object(
                vpn.pyotp.TOTP, "now", return_value=vpn.pyotp.TOTP(key).at(100)
            ),
        ):
            vpn.login("vpn.example", "Staff (Split)", "user", "pw", key)
        self.assertTrue(self.done.exists())

    def test_unexpected_code_never_prompts(self):
        self.client("input('Username: '); input('Password: '); input('Answer: ')")
        with (
            patch.object(vpn.getpass, "getpass") as prompt,
            self.assertRaises(SystemExit),
        ):
            vpn.login("vpn.example", "", "user", "pw", None)
        prompt.assert_not_called()

    def test_rejection(self):
        for body in [
            "input('Username: '); input('Username: ')",
            "input('Password: ')",
            "print('Certificate warning'); input('Username: ')",
        ]:
            self.client(body)
            with self.assertRaises(SystemExit):
                vpn.login("vpn.example", "", "user", "pw", "")
            self.assertFalse(self.done.exists())

    def test_reject_exposed_file(self):
        self.path.chmod(0o644)
        with self.assertRaises(SystemExit):
            vpn.load(self.path)

    def test_reject_symlink(self):
        other = self.path.with_name("other.json")
        other.symlink_to(self.path)
        with self.assertRaises(OSError):
            vpn.load(other)

    def test_password_only_and_disconnect(self):
        self.client(
            "assert input('Username: ') == 'user'\nassert input('Password: ') == 'pw'"
        )
        off, on = ("Disconnected", ""), ("Connected", "vpn.example")
        with (
            patch.object(vpn, "state", side_effect=[off, on, on, off]),
            patch.object(vpn, "query") as query,
        ):
            vpn.main("connect", "work")
            self.assertTrue(self.done.exists())
            vpn.main("disconnect", "work")
            query.assert_called_once_with("disconnect")

    def test_preserve(self):
        for status in ["Connected", "Unknown"]:
            with (
                patch.object(vpn, "state", return_value=(status, "vpn.example.org")),
                patch.object(vpn, "query") as query,
                patch.object(vpn, "login") as login,
            ):
                for action in ["connect", "disconnect"]:
                    with self.assertRaises(SystemExit):
                        vpn.main(action, "work")
                query.assert_not_called()
                login.assert_not_called()


if __name__ == "__main__":
    unittest.main()
