import os
from dotenv import load_dotenv

load_dotenv()

# Configuración de Supabase
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

# Configuración de n8n
N8N_WEBHOOK_URL = os.getenv("N8N_WEBHOOK_URL", "https://dajo06.app.n8n.cloud/webhook/incidente-reportado")
N8N_ENABLED = os.getenv("N8N_ENABLED", "True").lower() == "true"

# Configuración de la aplicación
APP_NAME = "Sistema Integral de Gestión SST Perú"
APP_VERSION = "1.0.0"

# Configuración de temas
THEME_CONFIG = {
    "primaryColor": "#1E3A8A",
    "backgroundColor": "#FFFFFF",
    "secondaryBackgroundColor": "#F0F2F6",
    "textColor": "#262730",
    "font": "sans serif"
}

# Roles y permisos
ROLES = {
    "Administrador": ["*"],
    "Supervisor SST": [
        "gestion_riesgos", "inspecciones", "incidentes", 
        "capacitacion", "epp", "documentos", "reportes"
    ],
    "Supervisor Area": [
        "gestion_riesgos", "inspecciones", "incidentes", "epp"
    ],
    "Trabajador": [
        "reportar_incidentes", "ver_capacitacion", "ver_epp"
    ],
    "Gerente": [
        "ver_reportes", "ver_indicadores", "ver_dashboard"
    ]
}

# Configuración de Storage
STORAGE_BUCKET_EVIDENCIAS = "evidencias"
STORAGE_BUCKET_DOCUMENTOS = "documentos"
STORAGE_BUCKET_CAPACITACION = "capacitacion"

# Configuración de notificaciones
NOTIFICATION_CONFIG = {
    "email_enabled": True,
    "webhook_enabled": N8N_ENABLED,
    "timeout_seconds": 5
}