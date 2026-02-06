# 本地音乐播放器 (Local Music Player)

基于 Python + Tkinter (ttkbootstrap) 开发的轻量级本地音乐播放器。

## ✨ 功能特点

*   **多格式支持**: 支持 MP3, FLAC, OGG, WAV 等主流音频格式。
*   **歌词同步**:
    *   支持同名 `.lrc` 文件加载。
    *   **内嵌歌词支持**: 自动检测并显示 MP3 (ID3) 和 FLAC (Vorbis) 的内嵌歌词。
*   **播放列表管理**:
    *   支持添加文件夹（递归扫描）。
    *   **自动记忆**: 自动保存导入的文件夹，下次启动自动加载。
    *   **状态恢复**: 记录上次播放的歌曲、进度、音量和播放模式，启动时自动还原（暂停状态）。
*   **便捷控制**:
    *   播放/暂停、上一首/下一首、拖拽进度条、音量调节。
    *   **播放模式**: 支持顺序播放和随机播放切换。
*   **搜索与筛选**:
    *   支持按歌名或歌手实时搜索。
    *   支持“仅无内嵌歌词”筛选，方便整理曲库。
    *   支持一键定位当前播放歌曲。
*   **现代界面**: 采用深色主题 (Dark Mode)，简洁美观，全中文界面。

## 🛠️ 安装与运行

### 方式一：直接运行源码

1.  **安装依赖**:
    ```bash
    pip install -r requirements.txt
    ```
    (主要依赖: `pygame`, `ttkbootstrap`, `mutagen`)

2.  **启动程序**:
    ```bash
    python main.py
    ```

### 方式二：运行可执行文件

直接运行 `dist/LocalMusicPlayer.exe` 即可（无需安装 Python 环境）。

## 📦 打包构建

如果需要自行打包为 exe 文件，可以使用 `pyinstaller`：

1.  安装 PyInstaller:
    ```bash
    pip install pyinstaller
    ```

2.  执行打包命令:
    ```bash
    pyinstaller --noconsole --onefile --name="LocalMusicPlayer" --collect-all ttkbootstrap main.py
    ```
    打包完成后，可执行文件位于 `dist` 目录下。

## 📝 项目结构

*   `main.py`: 主程序入口，包含 UI 界面和交互逻辑。
*   `player.py`: 音频播放引擎封装 (基于 pygame)。
*   `utils.py`: 工具函数，负责元数据读取和歌词解析 (基于 mutagen)。
*   `config.json`: 自动生成的配置文件，存储播放列表和状态。

---
Created with ❤️ by Trae AI.
