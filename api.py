import requests
import config

# Usar un Session de requests mejora el rendimiento al reutilizar conexiones
session = requests.Session()
session.headers.update({'Content-Type': 'application/json'})

def consultar_estado(windows_username):
    url = f"{config.SERVER_URL.rstrip('/')}{config.RUTAS['ESTADO']}"
    try:
        res = session.get(url, params={"windows_user": windows_username}, timeout=10)
        res.raise_for_status()
        return res.json()
    except requests.RequestException as e:
        status = e.response.status_code if e.response else 'Sin conexión'
        print(f"[api] consultarEstado falló: HTTP {status}")
        return None

def enviar_reporte(reporte):
    url = f"{config.SERVER_URL.rstrip('/')}{config.RUTAS['REPORTE']}"
    try:
        res = session.post(url, json=reporte, timeout=10)
        res.raise_for_status()
        print("[api] Reporte enviado correctamente.")
        return True
    except requests.RequestException as e:
        status = e.response.status_code if e.response else 'Sin conexión'
        print(f"[api] enviarReporte falló: HTTP {status}")
        return False

def enviar_ping(windows_username, jornada_id):
    url = f"{config.SERVER_URL.rstrip('/')}{config.RUTAS['PING']}"
    try:
        session.post(url, json={
            "windows_user": windows_username,
            "jornada_id": jornada_id
        }, timeout=5)
    except requests.RequestException:
        pass # Silencioso como en la versión JS
