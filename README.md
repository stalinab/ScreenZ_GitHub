# ScreenZ

ScreenZ is an automated background screen capture tool written in Python. It captures the screen at customizable intervals and automatically uploads the screenshots to a specified Google Drive folder. It is designed to be completely invisible and runs efficiently in the background without a console window.

## Features

- **Automated Capture:** Captures the full screen at user-defined intervals (e.g., every 30 seconds).
- **Silent Background Execution:** Runs invisibly without keeping a console window open.
- **Google Drive Integration:** Automatically uploads captures to a designated Google Drive folder.
- **Global Hotkey:** Easily stop the background process at any time by pressing `Ctrl + Shift + Q`.
- **Auto Cleanup:** A dedicated stop script manages safely terminating the process and cleaning up residual local files if desired.
- **Standalone Executable:** Can be compiled into a single `.exe` file using PyInstaller for easy distribution.

## Requirements

The project uses Python 3.11+. Install dependencies via `pip`:

```bash
pip install -r requirements.txt
```

### Dependencies
- `mss` (Fast cross-platform screen capturing)
- `keyboard` (Global hotkey hooking)
- `google-api-python-client`, `google-auth-httplib2`, `google-auth-oauthlib` (Google Drive integration)

## Google Drive Setup

To enable Google Drive uploads, you must supply your own Google Cloud OAuth 2.0 credentials.

1. Go to the [Google Cloud Console](https://console.cloud.google.com/).
2. Create a new project and enable the **Google Drive API**.
3. Configure the OAuth consent screen and add yourself as a test user.
4. Create **OAuth Client ID** credentials (Application type: Desktop App).
5. Download the `credentials.json` file.
6. Either place `credentials.json` in the same folder as the script, OR encode it to base64 and place the string in the `EMBEDDED_CREDENTIALS` variable inside `ScreenZ_AIO.py`.

On the first run, a browser window will open asking you to authorize the application. A `token.json` file will be generated (or embedded) to handle future authentications automatically.

## Usage

### Running from source

1. Double click `ScreenZ_AIO.py` or run via terminal:
   ```bash
   pythonw ScreenZ_AIO.py
   ```
2. The program will generate a `config.json` file on first run. You can edit this file to change the capture interval, output path, etc.
3. To stop the program, press `Ctrl + Shift + Q` or run `StopScreenZ_AIO.py`.

### Building the Executable

You can build the standalone executables using PyInstaller:

```bash
pyinstaller --onefile --noconsole --name "ScreenZ" ScreenZ_AIO.py
pyinstaller --onefile --noconsole --name "StopScreenZ" StopScreenZ_AIO.py
```

## Security Note

**DO NOT COMMIT** your `credentials.json`, `token.json`, or any embedded base64 credential strings to version control. Ensure you have stripped any personal API keys from `ScreenZ_AIO.py` before sharing or forking this project.
