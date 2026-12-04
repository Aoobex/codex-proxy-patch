# Codex Proxy Patch

[简体中文](README.md) · [Download for Windows](https://github.com/Aoobex/codex-proxy-patch/releases/latest)

If Codex repeatedly shows `Reconnecting… 1/5` at startup or when sending a message, its WebSocket connection may be missing your local HTTP proxy. This Windows desktop utility adds `HTTP_PROXY`, `HTTPS_PROXY`, and `NO_PROXY` to Codex’s `.env` and lets you remove the patch in one click. It is intended for users who already run a local proxy.

![Codex Proxy Patch window](docs/screenshot-en.png)

## Use the app

1. Download `Codex-Proxy-Patch-Windows-x64.zip` from [Releases](https://github.com/Aoobex/codex-proxy-patch/releases/latest), extract the entire folder, and double-click `Codex-Proxy-Patch.exe` inside it. The unsigned portable app requires neither Python nor administrator privileges.
2. Start your proxy. The app reads the fixed local HTTP proxy from Windows or accepts a manual address such as `127.0.0.1:7890`. If you use a PAC script or SOCKS, enter the local HTTP or mixed port supplied by your proxy app.
3. Select **Install patch**, fully quit Codex, then relaunch it and check whether the retries have stopped. If the app displays **Existing patch detected**, choose **Adopt existing patch** to manage the three settings previously added by the linked guide.
4. To undo the change, select **Uninstall patch** and restart Codex.

The app uses `CODEX_HOME` when set and defaults to `%USERPROFILE%\.codex\.env`. Installation adds a marked block and removal deletes that block while preserving other contents. A newly created `.env` is left empty after removal. Adoption is available when the file contains exactly the three settings from the guide. Uninstalling an adopted patch removes those settings. Custom proxy settings and manually edited patch blocks are left in place for review.

Installation checks whether the local proxy port accepts a connection. End-to-end WebSocket reachability depends on your proxy routing, network, and Codex version.

## Run from source

Use Python 3.13 or later with Tcl/Tk on Windows 10 or 11.

```powershell
python main.py
python -m unittest -v
```

Build the portable app with 64-bit Python.

```powershell
python -m pip install pyinstaller==6.19.0
python -m PyInstaller --noconfirm --clean --onedir --windowed --name Codex-Proxy-Patch main.py
```

The output folder is `dist/Codex-Proxy-Patch`. This independent utility takes its configuration approach from the [Zhihu guide](https://zhuanlan.zhihu.com/p/2081342474635821624) and its visual cues from Apple’s [Liquid Glass](https://developer.apple.com/documentation/TechnologyOverviews/liquid-glass).
