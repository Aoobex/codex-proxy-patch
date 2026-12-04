# Codex 代理补丁

[English](README.en.md) · [下载 Windows 版](https://github.com/Aoobex/codex-proxy-patch/releases/latest)

Codex 启动或发消息时反复出现 `Reconnecting… 1/5`，有时是因为 WebSocket 没有走本机 HTTP 代理。这个 Windows 桌面工具把 `HTTP_PROXY`、`HTTPS_PROXY` 和 `NO_PROXY` 写入 Codex 的 `.env`，并提供一键卸载。适合已经运行本机代理软件的用户。

![Codex 代理补丁界面](docs/screenshot.png)

## 使用

1. 从 [Releases](https://github.com/Aoobex/codex-proxy-patch/releases/latest) 下载 `Codex-Proxy-Patch-Windows-x64.zip`，解压整个文件夹，再双击其中的 `Codex-Proxy-Patch.exe`。发布包无需安装 Python，也无需管理员权限。发布包未签名。
2. 先启动代理软件。程序会读取 Windows 的固定本机 HTTP 代理地址，也可以手动填写，例如 `127.0.0.1:7890`。PAC 脚本和 SOCKS 端口请改用代理软件提供的本机 HTTP 或混合端口。
3. 点 **安装补丁**，然后完全退出并重新打开 Codex，再检查 `Reconnecting` 是否消失。如果界面显示 **检测到旧补丁**，点 **接管旧补丁**，即可管理之前按教程写入的三行配置。
4. 要恢复原状，点 **卸载补丁**，然后重启 Codex。

程序优先使用 `CODEX_HOME`，默认位置为 `%USERPROFILE%\.codex\.env`。安装会插入带标记的配置块，卸载只移除该块，保留其他内容。如果文件原本不存在，卸载会留下一份空 `.env`。旧补丁接管仅匹配文件中恰好有教程的三行设置，此后卸载会移除这三项。如果检测到自定义代理设置或补丁块被手动修改，程序会保留文件并提示检查。

安装时会检查代理端口是否可连接。端口可连接只能证明本机有服务监听，WebSocket 能否连通仍取决于代理的路由规则、当前网络和 Codex 版本。

## 源码运行

在 Windows 10 或 11 上使用 Python 3.13 或更高版本，安装时保留 Tcl/Tk 组件。

```powershell
python main.py
python -m unittest -v
```

用 64 位 Python 构建便携版。

```powershell
python -m pip install pyinstaller==6.19.0
python -m PyInstaller --noconfirm --clean --onedir --windowed --name Codex-Proxy-Patch main.py
```

产物位于 `dist/Codex-Proxy-Patch`。这是独立工具。配置灵感来自[知乎教程](https://zhuanlan.zhihu.com/p/2081342474635821624)，界面参考了 Apple 的 [Liquid Glass](https://developer.apple.com/documentation/TechnologyOverviews/liquid-glass) 材质和交互。
