#!/usr/bin/env python3
"""
Módulo para subir archivos a Google Drive.
Maneja autenticación OAuth2 y subida de archivos.
"""

import os
import logging
from pathlib import Path
from typing import Optional

# Rutas de archivos de autenticación
SCRIPT_DIR = Path(__file__).parent
CREDENTIALS_FILE = SCRIPT_DIR / "credentials.json"
TOKEN_FILE = SCRIPT_DIR / "token.json"

# Scopes necesarios para Google Drive
SCOPES = ['https://www.googleapis.com/auth/drive.file']

logger = logging.getLogger("ScreenZ")


def is_drive_available() -> bool:
    """Verifica si las dependencias de Google Drive están instaladas."""
    try:
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build
        return True
    except ImportError:
        return False


def is_drive_configured() -> bool:
    """Verifica si Google Drive está configurado (existe credentials.json)."""
    return CREDENTIALS_FILE.exists()


def get_drive_service():
    """
    Obtiene el servicio de Google Drive autenticado.
    Retorna None si no está configurado o hay error.
    """
    if not is_drive_available():
        logger.error("Dependencias de Google Drive no instaladas. Ejecuta: pip install -r requirements.txt")
        return None
    
    if not is_drive_configured():
        logger.error(f"Archivo credentials.json no encontrado en {SCRIPT_DIR}")
        logger.error("Sigue las instrucciones en SETUP_GOOGLE_DRIVE.md")
        return None
    
    try:
        from google.oauth2.credentials import Credentials
        from google.auth.transport.requests import Request
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
        
        creds = None
        
        # Cargar token existente si existe
        if TOKEN_FILE.exists():
            creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)
        
        # Si no hay credenciales válidas, autenticar
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                # Refrescar token expirado
                creds.refresh(Request())
                logger.info("Token de Google Drive renovado automáticamente")
            else:
                # Primera autenticación - abre el navegador
                logger.info("Iniciando autenticación de Google Drive...")
                flow = InstalledAppFlow.from_client_secrets_file(
                    str(CREDENTIALS_FILE), SCOPES
                )
                creds = flow.run_local_server(port=0)
                logger.info("Autenticación de Google Drive completada")
            
            # Guardar token para próximas ejecuciones
            with open(TOKEN_FILE, 'w', encoding='utf-8') as token:
                token.write(creds.to_json())
        
        # Construir servicio de Drive
        service = build('drive', 'v3', credentials=creds)
        return service
        
    except Exception as e:
        logger.error(f"Error conectando a Google Drive: {e}")
        return None


def get_or_create_folder(service, folder_name: str, parent_id: str = None) -> Optional[str]:
    """
    Obtiene el ID de una carpeta en Drive, o la crea si no existe.
    
    Args:
        service: Servicio de Google Drive
        folder_name: Nombre de la carpeta
        parent_id: ID de la carpeta padre (None = raíz)
    
    Returns:
        ID de la carpeta o None si hay error
    """
    try:
        # Buscar carpeta existente
        query = f"name='{folder_name}' and mimeType='application/vnd.google-apps.folder' and trashed=false"
        if parent_id:
            query += f" and '{parent_id}' in parents"
        
        results = service.files().list(
            q=query,
            spaces='drive',
            fields='files(id, name)'
        ).execute()
        
        files = results.get('files', [])
        
        if files:
            # Carpeta encontrada
            return files[0]['id']
        
        # Crear carpeta
        file_metadata = {
            'name': folder_name,
            'mimeType': 'application/vnd.google-apps.folder'
        }
        if parent_id:
            file_metadata['parents'] = [parent_id]
        
        folder = service.files().create(
            body=file_metadata,
            fields='id'
        ).execute()
        
        logger.info(f"Carpeta '{folder_name}' creada en Google Drive")
        return folder.get('id')
        
    except Exception as e:
        logger.error(f"Error con carpeta de Drive: {e}")
        return None


def upload_file(service, file_path: str, folder_id: str = None) -> Optional[str]:
    """
    Sube un archivo a Google Drive.
    
    Args:
        service: Servicio de Google Drive
        file_path: Ruta local del archivo
        folder_id: ID de carpeta destino (None = raíz)
    
    Returns:
        ID del archivo subido o None si hay error
    """
    try:
        from googleapiclient.http import MediaFileUpload
        
        file_path = Path(file_path)
        
        if not file_path.exists():
            logger.error(f"Archivo no existe: {file_path}")
            return None
        
        file_metadata = {'name': file_path.name}
        if folder_id:
            file_metadata['parents'] = [folder_id]
        
        # Determinar MIME type
        mime_type = 'image/png'
        if file_path.suffix.lower() == '.jpg' or file_path.suffix.lower() == '.jpeg':
            mime_type = 'image/jpeg'
        
        media = MediaFileUpload(
            str(file_path),
            mimetype=mime_type,
            resumable=True
        )
        
        file = service.files().create(
            body=file_metadata,
            media_body=media,
            fields='id'
        ).execute()
        
        return file.get('id')
        
    except Exception as e:
        logger.error(f"Error subiendo archivo a Drive: {e}")
        return None


class DriveUploader:
    """Clase para manejar subidas a Google Drive de forma eficiente."""
    
    def __init__(self, folder_name: str = "ScreenZ_Capturas"):
        """
        Inicializa el uploader.
        
        Args:
            folder_name: Nombre de la carpeta en Drive donde guardar capturas
        """
        self.folder_name = folder_name
        self.service = None
        self.folder_id = None
        self.initialized = False
    
    def initialize(self) -> bool:
        """
        Inicializa la conexión a Google Drive.
        Retorna True si se conectó correctamente.
        """
        if not is_drive_available():
            logger.warning("Google Drive no disponible - dependencias no instaladas")
            return False
        
        if not is_drive_configured():
            logger.warning("Google Drive no configurado - falta credentials.json")
            return False
        
        self.service = get_drive_service()
        if not self.service:
            return False
        
        # Obtener o crear carpeta
        self.folder_id = get_or_create_folder(self.service, self.folder_name)
        if not self.folder_id:
            logger.error(f"No se pudo crear/encontrar carpeta '{self.folder_name}' en Drive")
            return False
        
        self.initialized = True
        logger.info(f"Google Drive inicializado - Carpeta: {self.folder_name}")
        return True
    
    def upload(self, file_path: str) -> bool:
        """
        Sube un archivo a Google Drive.
        
        Args:
            file_path: Ruta local del archivo a subir
        
        Returns:
            True si se subió correctamente
        """
        if not self.initialized:
            if not self.initialize():
                return False
        
        file_id = upload_file(self.service, file_path, self.folder_id)
        
        if file_id:
            logger.info(f"Subido a Drive: {Path(file_path).name}")
            return True
        
        return False


# Para pruebas directas del módulo
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    print("Probando conexión a Google Drive...")
    
    if not is_drive_configured():
        print(f"\n❌ No se encontró credentials.json en {SCRIPT_DIR}")
        print("Sigue las instrucciones en SETUP_GOOGLE_DRIVE.md")
    else:
        uploader = DriveUploader("ScreenZ_Test")
        if uploader.initialize():
            print("\n✅ Conexión exitosa a Google Drive!")
            print(f"Carpeta: {uploader.folder_name}")
        else:
            print("\n❌ Error conectando a Google Drive")
