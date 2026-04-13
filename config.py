# config.py - Configuración central del agente en Python

# URL base del servidor corporativo
SERVER_URL = "http://192.168.31.28:9000/"

# Cada cuántos segundos consulta si hay jornada activa (modo espera)
POLLING_INTERVALO_SEG = 30

# Cada cuántos segundos captura actividad (modo monitoreo)
CAPTURA_INTERVALO_SEG = 5

# Segundos de inactividad de periféricos para considerar al usuario inactivo
UMBRAL_IDLE_SEG = 100 # casi 2 minutos

# Rutas de la API 
RUTAS = {
    "ESTADO":  "/api/jornada/estado",
    "REPORTE": "/api/jornada/reporte",
    "PING":    "/api/jornada/ping",
}

# Mapeo de nombres de apps mostrados por active-win a nombres ejecutables (en minúsculas)
APP_NAME_MAPPING = {
    "microsoft excel": "excel.exe",
    "microsoft outlook": "outlook.exe",
    "microsoft edge": "edge.exe",
    "google chrome": "chrome.exe",
    "visual studio code": "code.exe",
    "vs code": "code.exe",
    "microsoft teams": "teams.exe",
    "mozilla firefox": "firefox.exe",
    "notepad": "notepad.exe",
    "slack": "slack.exe",
    "discord": "discord.exe",
}

# Aplicaciones del sistema que ignoramos al monitorear
IGNORED_APPS = {
    "explorer.exe",
    "taskmgr.exe",
    "lockapp.exe",
    "searchapp.exe",
    "applicationframehost.exe",
    "systemsettings.exe",
    "shellexperiencehost.exe",
}
