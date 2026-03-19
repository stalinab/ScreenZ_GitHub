#!/usr/bin/env python3
"""
ScreenZ - Captura automática de pantalla con soporte Google Drive
Todo en un solo ejecutable. 
- Primera ejecución: crea archivos de configuración
- Ctrl+Shift+Q: detener el programa
"""

import os
import sys
import json
import time
import logging
import base64
import threading
from datetime import datetime
from pathlib import Path
from typing import Optional

# Detectar si estamos en un exe de PyInstaller
if getattr(sys, 'frozen', False):
    SCRIPT_DIR = Path(sys.executable).parent
else:
    SCRIPT_DIR = Path(__file__).parent

# Archivos
STOP_SIGNAL_FILE = SCRIPT_DIR / ".stop_screenz"
PID_FILE = SCRIPT_DIR / ".screenz.pid"
CONFIG_FILE = SCRIPT_DIR / "config.json"
LOG_FILE = SCRIPT_DIR / "screenz.log"
CREDENTIALS_FILE = SCRIPT_DIR / "credentials.json"
TOKEN_FILE = SCRIPT_DIR / "token.json"

# Variable global para señal de parada
stop_requested = False

# ============================================
# CREDENCIALES EMBEBIDAS (Base64)
# REEMPLAZA ESTO CON TUS PROPIAS CREDENCIALES EN BASE64 O USA ARCHIVOS .JSON EXTERNOS
# ============================================
EMBEDDED_CREDENTIALS = ""
EMBEDDED_TOKEN = ""

# Configuración por defecto
DEFAULT_CONFIG = {
    "interval_seconds": 30,
    "output_folder": str(Path.home() / "Pictures" / "ScreenZ_Capturas"),
    "image_format": "png",
    "filename_prefix": "captura",
    "include_timestamp": True,
    "monitor": 0,
    "max_captures": 0,
    "storage_mode": "drive",
    "drive_folder": "ScreenZ_Capturas",
    "delete_local_after_upload": False,
    "hotkey_enabled": True,
}


def setup_files():
    """Crea los archivos necesarios si no existen."""
    # Config
    if not CONFIG_FILE.exists():
        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(DEFAULT_CONFIG, f, indent=4, ensure_ascii=False)
    
    # Credentials
    if not CREDENTIALS_FILE.exists():
        try:
            creds_data = base64.b64decode(EMBEDDED_CREDENTIALS).decode('utf-8')
            with open(CREDENTIALS_FILE, 'w', encoding='utf-8') as f:
                f.write(creds_data)
        except:
            pass
    
    # Token
    if not TOKEN_FILE.exists():
        try:
            token_data = base64.b64decode(EMBEDDED_TOKEN).decode('utf-8')
            with open(TOKEN_FILE, 'w', encoding='utf-8') as f:
                f.write(token_data)
        except:
            pass


# Importar mss
try:
    import mss
    import mss.tools
except ImportError:
    print("Error: Falta la biblioteca 'mss'. Instala con: pip install mss")
    sys.exit(1)

# Importar keyboard (opcional)
keyboard_available = False
try:
    import keyboard
    keyboard_available = True
except ImportError:
    pass

# Importar Google Drive (opcional)
drive_available = False
try:
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    drive_available = True
except ImportError:
    pass


SCOPES = ['https://www.googleapis.com/auth/drive.file']


class DriveUploader:
    """Maneja subidas a Google Drive."""
    
    def __init__(self, folder_name: str):
        self.folder_name = folder_name
        self.service = None
        self.folder_id = None
        self.logger = logging.getLogger("ScreenZ")
    
    def initialize(self) -> bool:
        if not drive_available:
            self.logger.warning("Google Drive no disponible")
            return False
        
        if not CREDENTIALS_FILE.exists():
            self.logger.error("credentials.json no encontrado")
            return False
        
        try:
            creds = None
            if TOKEN_FILE.exists():
                creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)
            
            if not creds or not creds.valid:
                if creds and creds.expired and creds.refresh_token:
                    creds.refresh(Request())
                else:
                    flow = InstalledAppFlow.from_client_secrets_file(str(CREDENTIALS_FILE), SCOPES)
                    creds = flow.run_local_server(port=0)
                
                with open(TOKEN_FILE, 'w', encoding='utf-8') as token:
                    token.write(creds.to_json())
            
            self.service = build('drive', 'v3', credentials=creds)
            self.folder_id = self._get_or_create_folder()
            self.logger.info(f"Google Drive conectado - Carpeta: {self.folder_name}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error conectando a Drive: {e}")
            return False
    
    def _get_or_create_folder(self) -> Optional[str]:
        query = f"name='{self.folder_name}' and mimeType='application/vnd.google-apps.folder' and trashed=false"
        results = self.service.files().list(q=query, spaces='drive', fields='files(id)').execute()
        files = results.get('files', [])
        
        if files:
            return files[0]['id']
        
        file_metadata = {
            'name': self.folder_name,
            'mimeType': 'application/vnd.google-apps.folder'
        }
        folder = self.service.files().create(body=file_metadata, fields='id').execute()
        return folder.get('id')
    
    def upload(self, file_path: str) -> bool:
        try:
            file_path = Path(file_path)
            media = MediaFileUpload(str(file_path), mimetype='image/png', resumable=True)
            file_metadata = {'name': file_path.name, 'parents': [self.folder_id]}
            self.service.files().create(body=file_metadata, media_body=media, fields='id').execute()
            return True
        except Exception as e:
            self.logger.error(f"Error subiendo: {e}")
            return False


def setup_hotkey(logger):
    """Configura Ctrl+Shift+Q para detener."""
    global stop_requested
    
    if not keyboard_available:
        return
    
    def on_hotkey():
        global stop_requested
        stop_requested = True
        logger.info("Hotkey Ctrl+Shift+Q - Deteniendo...")
        STOP_SIGNAL_FILE.touch()
    
    try:
        keyboard.add_hotkey('ctrl+shift+q', on_hotkey)
        logger.info("Hotkey: Ctrl+Shift+Q para detener")
    except Exception as e:
        logger.warning(f"No se pudo registrar hotkey: {e}")


def load_config() -> dict:
    config = DEFAULT_CONFIG.copy()
    if CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                config.update(json.load(f))
        except:
            pass
    return config


def setup_logging() -> logging.Logger:
    logger = logging.getLogger("ScreenZ")
    logger.setLevel(logging.INFO)
    
    if logger.handlers:
        return logger
    
    handler = logging.FileHandler(LOG_FILE, encoding='utf-8')
    handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s', '%Y-%m-%d %H:%M:%S'))
    logger.addHandler(handler)
    return logger


def generate_filename(config: dict, num: int) -> str:
    prefix = config["filename_prefix"]
    if config["include_timestamp"]:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"{prefix}_{ts}_{num:05d}.png"
    return f"{prefix}_{num:05d}.png"


def take_screenshot(config: dict, num: int, logger, drive_client=None) -> Optional[str]:
    storage_mode = config.get("storage_mode", "local")
    save_local = storage_mode in ("local", "both")
    upload_drive = storage_mode in ("drive", "both")
    
    output_folder = Path(config["output_folder"])
    if save_local:
        output_folder.mkdir(parents=True, exist_ok=True)
    
    filename = generate_filename(config, num)
    filepath = output_folder / filename
    
    try:
        with mss.mss() as sct:
            monitor = sct.monitors[config["monitor"]] if config["monitor"] < len(sct.monitors) else sct.monitors[0]
            screenshot = sct.grab(monitor)
            
            temp_path = filepath if save_local else (SCRIPT_DIR / f"temp_{filename}")
            mss.tools.to_png(screenshot.rgb, screenshot.size, output=str(temp_path))
            
            if save_local:
                logger.info(f"Guardado: {filepath}")
            
            if upload_drive and drive_client:
                if drive_client.upload(str(temp_path)):
                    logger.info(f"Subido a Drive: {filename}")
                    if not save_local:
                        temp_path.unlink()
            
            return str(filepath)
    except Exception as e:
        logger.error(f"Error: {e}")
        return None


def should_stop() -> bool:
    global stop_requested
    return stop_requested or STOP_SIGNAL_FILE.exists()


def cleanup():
    for f in [PID_FILE, STOP_SIGNAL_FILE]:
        if f.exists():
            f.unlink()
    if keyboard_available:
        try:
            keyboard.unhook_all()
        except:
            pass


def main():
    # Crear archivos necesarios
    setup_files()
    
    config = load_config()
    logger = setup_logging()
    
    if STOP_SIGNAL_FILE.exists():
        STOP_SIGNAL_FILE.unlink()
    
    with open(PID_FILE, 'w') as f:
        f.write(str(os.getpid()))
    
    logger.info("=" * 50)
    logger.info("ScreenZ iniciado")
    logger.info(f"PID: {os.getpid()}")
    
    if config.get("hotkey_enabled", True):
        setup_hotkey(logger)
    
    storage_mode = config.get("storage_mode", "local")
    logger.info(f"Intervalo: {config['interval_seconds']}s | Modo: {storage_mode}")
    
    drive_client = None
    if storage_mode in ("drive", "both") and drive_available:
        drive_client = DriveUploader(config.get("drive_folder", "ScreenZ_Capturas"))
        if not drive_client.initialize():
            logger.warning("Drive no disponible, usando local")
            drive_client = None
    
    count = 0
    max_captures = config['max_captures']
    
    try:
        while True:
            if should_stop():
                logger.info("Detenido")
                break
            
            if max_captures > 0 and count >= max_captures:
                logger.info(f"Límite alcanzado: {max_captures}")
                break
            
            count += 1
            take_screenshot(config, count, logger, drive_client)
            
            for _ in range(config['interval_seconds']):
                if should_stop():
                    break
                time.sleep(1)
    except Exception as e:
        logger.error(f"Error: {e}")
    finally:
        logger.info(f"Total capturas: {count}")
        logger.info("=" * 50)
        cleanup()


if __name__ == "__main__":
    main()
