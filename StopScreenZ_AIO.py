#!/usr/bin/env python3
"""StopScreenZ - Detiene ScreenZ y limpia todos los archivos"""

import os
import sys
import time
from pathlib import Path

if getattr(sys, 'frozen', False):
    SCRIPT_DIR = Path(sys.executable).parent
    EXE_NAME = Path(sys.executable).name
else:
    SCRIPT_DIR = Path(__file__).parent
    EXE_NAME = None

# Archivos a eliminar
FILES_TO_DELETE = [
    ".stop_screenz",
    ".screenz.pid",
    "screenz.log",
    "config.json",
    "credentials.json", 
    "token.json",
    "ScreenZ.exe",
]

def main():
    print("=" * 45)
    print("  StopScreenZ - Detener y Limpiar")
    print("=" * 45)
    print()
    
    # 1. Detener ScreenZ
    stop_file = SCRIPT_DIR / ".stop_screenz"
    pid_file = SCRIPT_DIR / ".screenz.pid"
    
    if pid_file.exists():
        print("[1/2] Deteniendo ScreenZ...")
        stop_file.touch()
        
        for i in range(5):
            time.sleep(1)
            print(f"      Esperando... {5-i}s")
            if not pid_file.exists():
                print("      ScreenZ detenido!")
                break
    else:
        print("[1/2] ScreenZ no esta ejecutandose")
    
    print()
    
    # 2. Eliminar archivos
    print("[2/2] Eliminando archivos...")
    deleted = 0
    
    for filename in FILES_TO_DELETE:
        filepath = SCRIPT_DIR / filename
        if filepath.exists():
            try:
                filepath.unlink()
                print(f"      Eliminado: {filename}")
                deleted += 1
            except Exception as e:
                print(f"      Error con {filename}: {e}")
    
    print()
    print(f"Archivos eliminados: {deleted}")
    print()
    
    # 3. Auto-eliminarse
    if EXE_NAME:
        print("Este programa se eliminara al cerrar.")
        print()
        input("Presiona Enter para finalizar...")
        
        # Crear batch temporal para auto-eliminarse
        bat_path = SCRIPT_DIR / "_cleanup.bat"
        exe_path = SCRIPT_DIR / EXE_NAME
        
        bat_content = f'''@echo off
ping localhost -n 2 > nul
del "{exe_path}" /f /q
del "{bat_path}" /f /q
'''
        with open(bat_path, 'w') as f:
            f.write(bat_content)
        
        # Ejecutar el batch en segundo plano
        os.system(f'start /b "" "{bat_path}"')
    else:
        input("Presiona Enter para cerrar...")

if __name__ == "__main__":
    main()
