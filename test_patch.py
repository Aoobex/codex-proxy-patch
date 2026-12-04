import codecs
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch as mock

import patch


class PatchTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / ".env"
        self.endpoint = "http://127.0.0.1:7892"

    def test_install_and_uninstall_on_fresh_directory(self):
        patch.apply(self.path, "install", self.endpoint)
        self.assertEqual(patch.status(self.path).endpoint, self.endpoint)
        with self.assertRaisesRegex(patch.PatchError, "changed"):
            patch.apply(self.path, "install", self.endpoint)
        patch.apply(self.path, "uninstall")
        self.assertEqual(self.path.read_bytes(), b"")

    def test_round_trip_preserves_utf8_bom_line_endings_and_no_final_newline(self):
        original = codecs.BOM_UTF8 + '# 示例\r\nAPI_TIMEOUT="40"'.encode()
        self.path.write_bytes(original)
        patch.apply(self.path, "install", self.endpoint)
        self.assertTrue(self.path.read_bytes().startswith(codecs.BOM_UTF8 + patch.BEGIN + b"\r\n"))
        self.assertTrue(self.path.read_bytes().endswith(original[len(codecs.BOM_UTF8):]))
        patch.apply(self.path, "uninstall")
        self.assertEqual(self.path.read_bytes(), original)

    def test_uninstall_preserves_settings_added_after_install(self):
        patch.apply(self.path, "install", self.endpoint)
        appended = b'FEATURE_FLAG=1\nALL_PROXY=http://localhost:7300\n'
        with self.path.open("ab") as output:
            output.write(appended)
        self.assertTrue(patch.status(self.path).extra)
        patch.apply(self.path, "uninstall")
        self.assertEqual(self.path.read_bytes(), appended)

    def test_existing_article_patch_can_be_adopted_then_uninstalled(self):
        original = b"\n".join(patch.settings(self.endpoint)) + b"\n"
        self.path.write_bytes(original)
        self.assertEqual(patch.status(self.path).kind, "legacy")
        with self.assertRaisesRegex(patch.PatchError, "changed"):
            patch.apply(self.path, "uninstall")
        patch.apply(self.path, "adopt")
        self.assertEqual(patch.status(self.path).kind, "installed")
        patch.apply(self.path, "uninstall")
        self.assertEqual(self.path.read_bytes(), b"")

    def test_conflicting_entries_are_untouched(self):
        original = b'export https_proxy = "http://example.org:3128"\n'
        self.path.write_bytes(original)
        self.assertEqual(patch.status(self.path).kind, "conflict")
        with self.assertRaisesRegex(patch.PatchError, "changed"):
            patch.apply(self.path, "install", self.endpoint)
        self.assertEqual(self.path.read_bytes(), original)

    def test_edited_patch_is_untouched(self):
        patch.apply(self.path, "install", self.endpoint)
        edited = self.path.read_bytes().replace(b'NO_PROXY="localhost', b'NO_PROXY="example.org,localhost')
        self.path.write_bytes(edited)
        self.assertEqual(patch.status(self.path).kind, "conflict")
        with self.assertRaisesRegex(patch.PatchError, "changed"):
            patch.apply(self.path, "uninstall")
        self.assertEqual(self.path.read_bytes(), edited)

    def test_failed_replace_preserves_original_and_removes_temp_file(self):
        self.path.write_bytes(b"FEATURE_FLAG=1\n")
        with mock("patch.replace_existing", side_effect=PermissionError):
            with self.assertRaises(PermissionError):
                patch.apply(self.path, "install", self.endpoint)
        self.assertEqual(self.path.read_bytes(), b"FEATURE_FLAG=1\n")
        self.assertEqual(list(self.path.parent.glob(".codex-proxy-patch-*")), [])

    def test_uses_custom_codex_home(self):
        with mock.dict("patch.os.environ", {"CODEX_HOME": str(self.path.parent)}):
            self.assertEqual(patch.home_path(), self.path.resolve())

    def test_only_local_http_ports_are_allowed(self):
        for address in ("remote.example:1234", "http://name:pass@localhost:7890", "localhost:65536",
                        "localhost:0", "socks5://localhost:7890", "localhost:7890/path"):
            with self.subTest(address=address), self.assertRaisesRegex(patch.PatchError, "endpoint"):
                patch.proxy_endpoint(address)
        self.assertEqual(patch.proxy_endpoint("[::1]:7892"), "http://[::1]:7892")


if __name__ == "__main__":
    unittest.main()
