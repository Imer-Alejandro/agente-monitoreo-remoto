import datetime
from db import db
import config
from api import enviar_reporte

def parse_timestamp(iso_str):
    # Remueve la Z si existe y parsa la fecha ISO a datetime
    iso_str = iso_str.replace("Z", "+00:00")
    # Para Python < 3.11 sin datetime.fromisoformat estricto
    return datetime.datetime.fromisoformat(iso_str)

def calcular_duracion_total_seg(logs):
    if not logs:
        return 0
    timestamps = sorted([parse_timestamp(log['timestamp']).timestamp() for log in logs])
    primer = timestamps[0]
    ultimo = timestamps[-1]
    return max(config.CAPTURA_INTERVALO_SEG, round(ultimo - primer) + config.CAPTURA_INTERVALO_SEG)

def agrupar_por_app(logs):
    resumen = {}
    for log in logs:
        app = log.get('app_activa') or 'desconocido'
        if app not in resumen:
            resumen[app] = {'segundos': 0, 'eventos': 0}
        resumen[app]['segundos'] += config.CAPTURA_INTERVALO_SEG
        resumen[app]['eventos'] += 1

    resultado = []
    for nombre, data in resumen.items():
        resultado.append({
            "nombre": nombre,
            "segundos": data['segundos'],
            "pct": 0
        })
    return resultado

def calcular_reporte(jornada_id, windows_username):
    logs = db.get_logs_por_jornada(jornada_id)
    duracion_total_seg = calcular_duracion_total_seg(logs)
    
    total_requerido_seg = len([l for l in logs if l['es_requerida'] == 1]) * config.CAPTURA_INTERVALO_SEG
    total_externas_seg = len([l for l in logs if l['activo'] == 1 and l['es_requerida'] == 0]) * config.CAPTURA_INTERVALO_SEG
    total_inactivo_seg = len([l for l in logs if l['activo'] == 0]) * config.CAPTURA_INTERVALO_SEG
    total_activo_seg = duracion_total_seg - total_inactivo_seg

    detalle_apps = agrupar_por_app(logs)
    for app in detalle_apps:
        app['pct'] = round((app['segundos'] / duracion_total_seg * 100), 1) if duracion_total_seg > 0 else 0.0

    return {
        "jornada_id": jornada_id,
        "windows_user": windows_username,
        "pct_apps_requeridas": round((total_requerido_seg / duracion_total_seg * 100), 1) if duracion_total_seg > 0 else 0.0,
        "pct_apps_externas": round((total_externas_seg / duracion_total_seg * 100), 1) if duracion_total_seg > 0 else 0.0,
        "pct_inactividad": round((total_inactivo_seg / duracion_total_seg * 100), 1) if duracion_total_seg > 0 else 0.0,
        "pct_activo_total": round((total_activo_seg / duracion_total_seg * 100), 1) if duracion_total_seg > 0 else 0.0,
        "cambios_contexto": int(db.get_state('cambios_contexto') or '0'),
        "duracion_total_seg": duracion_total_seg,
        "detalle_apps": detalle_apps,
    }

def generar_y_enviar_reporte(jornada_id, windows_username):
    reporte = calcular_reporte(jornada_id, windows_username)
    ok = enviar_reporte(reporte)
    db.set_state('reporte_enviado', '1' if ok else '0')
    return ok
