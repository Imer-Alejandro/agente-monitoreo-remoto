import threading
import datetime
import config
from db import db
import ctypes
import psutil
import win32process
import win32gui

class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint)]

def get_idle_time_seg():
    lii = LASTINPUTINFO()
    lii.cbSize = ctypes.sizeof(LASTINPUTINFO)
    if ctypes.windll.user32.GetLastInputInfo(ctypes.byref(lii)):
        millis = ctypes.windll.kernel32.GetTickCount() - lii.dwTime
        return max(0.0, millis / 1000.0)
    return 0.0

def get_active_app_name():
    try:
        hwnd = win32gui.GetForegroundWindow()
        if not hwnd:
            return "desconocido"
        _, pid = win32process.GetWindowThreadProcessId(hwnd)
        try:
            process = psutil.Process(pid)
            return process.name().lower()
        except psutil.NoSuchProcess:
            pass
    except Exception:
        pass
    return "desconocido"

def normalizar_app(app_name):
    if not app_name:
        return "desconocido"
    name_lower = app_name.lower()
    if name_lower in config.APP_NAME_MAPPING:
        return config.APP_NAME_MAPPING[name_lower]
    return name_lower

def es_app_ignorada(app_name):
    return normalizar_app(app_name) in config.IGNORED_APPS

def es_app_requerida(app_name, apps_permitidas):
    if not apps_permitidas:
        return False
    nombre = normalizar_app(app_name)
    for app in apps_permitidas:
        if normalizar_app(app) == nombre:
            return True
    return False

class Monitor:
    def __init__(self):
        self.jornada_id = None
        self.apps_permitidas = []
        self.capture_timer = None
        self.last_app = None
        self.activo = False

    def capturar_actividad(self):
        try:
            app_name = get_active_app_name()
            es_ignorada = es_app_ignorada(app_name)
            es_requerida = es_app_requerida(app_name, self.apps_permitidas)
            idle_sec = get_idle_time_seg()
            
            is_active = (not es_ignorada) and (idle_sec < config.UMBRAL_IDLE_SEG)

            db.guardar_log({
                "jornada_id": self.jornada_id,
                "timestamp": datetime.datetime.utcnow().isoformat() + "Z",
                "app_activa": app_name,
                "es_requerida": 1 if es_requerida else 0,
                "activo": 1 if is_active else 0,
                "idle_seg": round(idle_sec)
            })

            if self.last_app and self.last_app != app_name:
                cambios = int(db.get_state('cambios_contexto') or '0')
                db.set_state('cambios_contexto', str(cambios + 1))
            
            self.last_app = app_name
        except Exception as e:
            print(f"[monitor] Error capturando actividad: {e}")
        finally:
            if self.activo:
                self.capture_timer = threading.Timer(config.CAPTURA_INTERVALO_SEG, self.capturar_actividad)
                self.capture_timer.start()

    def iniciar(self, jornada_id, apps_permitidas):
        self.jornada_id = jornada_id
        self.apps_permitidas = apps_permitidas or []
        self.last_app = None
        db.set_state('cambios_contexto', '0')
        self.activo = True
        
        # Iniciar loop async
        self.capturar_actividad()

    def detener(self):
        self.activo = False
        if self.capture_timer:
            self.capture_timer.cancel()
            self.capture_timer = None

monitor_agent = Monitor()
