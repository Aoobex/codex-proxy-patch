"""Manage the small dotenv block owned by Codex Proxy Patch."""

import codecs
from contextlib import contextmanager
import ctypes
from ctypes import wintypes
from dataclasses import dataclass
import msvcrt
import os
from pathlib import Path
import re
import tempfile
import winreg
from urllib.parse import urlsplit


BEGIN = b"# >>> Codex Proxy Patch >>>"
END = b"# <<< Codex Proxy Patch <<<"
BYPASS = "localhost,127.0.0.1,::1"
PROXY_KEY = re.compile(rb"(?im)^\s*(?:export[ \t]+)?(?:https?_proxy|all_proxy|no_proxy)(?:[ \t]*=|[ \t]*$)")
BLOCK = re.compile(rb"(?m)^" + BEGIN + rb"\r?\n([^\r\n]+)\r?\n([^\r\n]+)\r?\n([^\r\n]+)\r?\n" + END + rb"(?:\r?\n|\Z)")
LEGACY = re.compile(rb'(?m)^HTTP_PROXY=("?)(http://[^\s"\r\n]+)\1\r?\nHTTPS_PROXY=("?)\2\3\r?\nNO_PROXY=("?)localhost,127\.0\.0\.1,::1\4(?:\r?\n|\Z)')


@dataclass(frozen=True)
class State:
    kind: str
    endpoint: str = ""
    span: tuple[int, int] = (0, 0)
    extra: bool = False


class PatchError(Exception):
    pass


def proxy_endpoint(value):
    """Accept only a credential-free HTTP proxy on this machine."""
    try:
        match = re.fullmatch(r"(?:http://)?(localhost|127\.0\.0\.1|\[::1\]):([0-9]{1,5})", value.strip(), re.I)
        if match and 1 <= int(match[2]) <= 65535:
            return f"http://{match[1].lower()}:{int(match[2])}"
    except (TypeError, ValueError):
        pass
    raise PatchError("endpoint")


def home_path():
    override = os.environ.get("CODEX_HOME", "").strip()
    return (Path(override).resolve() if override else Path.home() / ".codex") / ".env"


def system_proxy():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Internet Settings") as key:
            if not winreg.QueryValueEx(key, "ProxyEnable")[0]:
                return ""
            raw = winreg.QueryValueEx(key, "ProxyServer")[0]
        if "=" in raw:
            entries = dict(pair.strip().split("=", 1) for pair in raw.split(";") if "=" in pair)
            raw = entries.get("https") or entries.get("http", "")
        return proxy_endpoint(raw)
    except (OSError, PatchError):
        return ""


def is_listening(endpoint):
    import socket

    address = urlsplit(proxy_endpoint(endpoint))
    try:
        with socket.create_connection((address.hostname, address.port), timeout=0.4):
            return True
    except OSError:
        return False


def settings(endpoint):
    return tuple(line.encode("ascii") for line in (
        f'HTTP_PROXY="{endpoint}"', f'HTTPS_PROXY="{endpoint}"', f'NO_PROXY="{BYPASS}"',
    ))


def split_bom(data):
    data.decode("utf-8-sig")
    if b"\x00" in data:
        raise PatchError("encoding")
    if data.startswith(codecs.BOM_UTF8):
        return codecs.BOM_UTF8, data[len(codecs.BOM_UTF8):]
    return b"", data


def inspect(body):
    markers = re.findall(rb"(?m)^\# (?:>>> Codex Proxy Patch >>>|<<< Codex Proxy Patch <<<)\r?$", body)
    block = BLOCK.search(body)
    if markers:
        if len(markers) == 2 and block and block.start() == 0:
            first = re.fullmatch(rb'HTTP_PROXY="([^"]+)"', block[1])
            if first:
                try:
                    endpoint = proxy_endpoint(first[1].decode("ascii"))
                    if block.groups() == settings(endpoint):
                        outside = body[:block.start()] + body[block.end():]
                        return State("installed", endpoint, block.span(), bool(PROXY_KEY.search(outside)))
                except (PatchError, UnicodeError):
                    pass
        return State("conflict")
    if not PROXY_KEY.search(body):
        return State("ready")
    legacy = LEGACY.fullmatch(body)
    if legacy:
        try:
            endpoint = proxy_endpoint(legacy[2].decode("ascii"))
            return State("legacy", endpoint, legacy.span())
        except (PatchError, UnicodeError):
            pass
    return State("conflict")


def read(path):
    if path.is_symlink() or path.is_junction():
        raise PatchError("link")
    try:
        return path.read_bytes()
    except FileNotFoundError:
        return None


def status(path):
    return inspect(split_bom(read(path) or b"")[1])


@contextmanager
def locked(path):
    # Keep the lock inode stable across launches so concurrent instances share it.
    with path.with_name(".codex-proxy-patch.lock").open("a+b") as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as error:
            raise PatchError("busy") from error
        try:
            yield
        finally:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)


def write_atomic(path, previous, data):
    # A private staging directory keeps unrelated dotenv values out of temp files
    # with broader access than the user's configuration.
    staging = Path(tempfile.mkdtemp(prefix=".codex-proxy-patch-", dir=path.parent))
    incoming = staging / "replacement.env"
    try:
        with incoming.open("xb") as output:
            output.write(data)
            output.flush()
            os.fsync(output.fileno())
        if read(path) != previous:
            raise PatchError("changed")
        if previous is None:
            os.rename(incoming, path)
        else:
            replace_existing(path, incoming)
    finally:
        incoming.unlink(missing_ok=True)
        if not any(staging.iterdir()):
            staging.rmdir()


def replace_existing(path, replacement):
    # ReplaceFileW retains the existing file's Windows ACL and other metadata.
    replace = ctypes.WinDLL("kernel32", use_last_error=True).ReplaceFileW
    replace.argtypes = (wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.LPCWSTR,
                        wintypes.DWORD, wintypes.LPVOID, wintypes.LPVOID)
    replace.restype = wintypes.BOOL
    backup = replacement.with_suffix(".original")
    if replace(str(path), str(replacement), str(backup), 0, None, None):
        backup.unlink(missing_ok=True)
        return
    error = ctypes.WinError(ctypes.get_last_error())
    if backup.exists() and not path.exists():
        os.rename(backup, path)
    raise error


def apply(path, action, endpoint=""):
    if action not in ("install", "adopt", "uninstall"):
        raise ValueError(action)
    if action == "install":
        endpoint = proxy_endpoint(endpoint)
    path.parent.mkdir(parents=True, exist_ok=True)
    with locked(path):
        previous = read(path)
        bom, body = split_bom(previous or b"")
        current = inspect(body)
        expected = {"install": "ready", "adopt": "legacy", "uninstall": "installed"}
        if current.kind != expected[action]:
            raise PatchError("changed")
        newline = b"\r\n" if b"\r\n" in body else b"\n"
        if action != "install":
            start, end = current.span
            body = body[:start] + body[end:]
        if action != "uninstall":
            selected = current.endpoint if action == "adopt" else endpoint
            body = newline.join((BEGIN, *settings(selected), END, b"")) + body
        write_atomic(path, previous, bom + body)
