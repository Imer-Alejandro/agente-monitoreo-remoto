import time
import datetime
import threading
import sys
import os

# Configurar logger local para capturar stdout/stderr sin consola
log_dir = os.path.join(os.environ.get('LOCALAPPDATA', os.path.expanduser('~')), 'AgenteMonitoreo')
os.makedirs(log_dir, exist_ok=True)
log_file_path = os.path.join(log_dir, 'agente.log')
sys.stdout = open(log_file_path, 'a', encoding='utf-8')
sys.stderr = sys.stdout

sys.stdout.write(f"\n[{datetime.datetime.now()}] ====== INICIO DEL AGENTE ======\n")
sys.stdout.flush()


import config
from db import db
from identidad import get_identidad
from polling import polling_agent
from monitor import monitor_agent     
from reporte import generar_y_enviar_reporte
from api import enviar_ping

# Estado en memoria
jornada_activa = False
jornada_actual_id = None
apps_permitidas = []
horario_fin = None
fin_timer = None

def reintentar_reportes_pendientes():
    jornada_pendiente = db.get_state('jornada_activa_id')
    print(f"[init] Hay un reporte pendiente de la jornada {jornada_pendiente}.")
    print("[init] Se intentara enviar...")
    
    # Try sending sync in init
    identidad = get_identidad()
    ok = generar_y_enviar_reporte(jornada_pendiente, identidad['windowsUsername'])
    if not ok:
        print('[init] Falló el reintento. Volverá a intentar en 1 minuto.')
        t = threading.Timer(60.0, reintentar_reportes_pendientes)
        t.daemon = True
        t.start()
    else:
        print('[init] Reporte pendiente enviado con éxito.')

def validar_hora(hora_str):
    if not isinstance(hora_str, str):
        return False
    partes = hora_str.split(':')
    if len(partes) != 2:
        return False
    try:
        h, m = int(partes[0]), int(partes[1])
        return 0 <= h < 24 and 0 <= m < 60
    except ValueError:
        return False

def build_horario(hora_inicio, hora_fin, now=None):
    if now is None:
        now = datetime.datetime.now()
        
    h_ini, m_ini = map(int, hora_inicio.split(':'))
    h_fin, m_fin = map(int, hora_fin.split(':'))
    
    inicio = now.replace(hour=h_ini, minute=m_ini, second=0, microsecond=0)
    fin = now.replace(hour=h_fin, minute=m_fin, second=0, microsecond=0)
    
    if fin <= inicio:
        fin += datetime.timedelta(days=1)
        
    return inicio, fin

def iniciar_monitoreo(jornada_id, apps, inicio, fin):
    global jornada_activa, jornada_actual_id, apps_permitidas, horario_fin, fin_timer
    print('[monitor] Iniciando captura de actividad...')
    
    polling_agent.stop()
    
    jornada_activa = True
    jornada_actual_id = jornada_id
    apps_permitidas = apps or []
    horario_fin = fin
    
    db.set_state('jornada_activa_id', str(jornada_id))
    db.set_state('reporte_enviado', '0')
    db.set_state('jornada_hora_inicio', datetime.datetime.now(datetime.UTC).replace(tzinfo=None).isoformat() + "Z")
    db.set_state('jornada_hora_fin', datetime.datetime.now(datetime.UTC).replace(tzinfo=None).isoformat() + "Z") # Temporal guard, could be `fin.isoformat()`
    
    monitor_agent.iniciar(jornada_id, apps_permitidas)
    
    ms_hasta_fin = max(0, (fin - datetime.datetime.now()).total_seconds())
    
    def fin_callback():
        finalizar_jornada('horario')
        
    if fin_timer:
        fin_timer.cancel()
    fin_timer = threading.Timer(ms_hasta_fin + 0.5, fin_callback)
    fin_timer.daemon = True
    fin_timer.start()

def finalizar_jornada(motivo):
    global jornada_activa, jornada_actual_id, apps_permitidas, horario_fin, fin_timer
    if not jornada_activa:
        print('[jornada] No hay jornada activa para finalizar.')
        return
        
    print(f"\n[jornada] Finalizando por: {motivo}")
    if fin_timer:
        fin_timer.cancel()
        fin_timer = None
        
    monitor_agent.detener()
    
    ident = get_identidad()
    ok = generar_y_enviar_reporte(jornada_actual_id, ident['windowsUsername'])
    if not ok:
        print('[jornada] No se pudo enviar el reporte. Quedará pendiente.')
        
    jornada_activa = False
    jornada_actual_id = None
    apps_permitidas = []
    horario_fin = None
    
    polling_agent.start(ident['windowsUsername'], manejar_estado)
    print('[agente] Volviendo a modo ESPERA...\n')

def manejar_estado(respuesta):
    if not respuesta:
        print('[polling] No se recibió respuesta del servidor.')
        return
        
    estado = respuesta.get('estado')
    jornada_id = respuesta.get('jornada_id')
    hora_inicio = respuesta.get('hora_inicio')
    hora_fin = respuesta.get('hora_fin')
    apps = respuesta.get('apps_permitidas', [])
    
    if not validar_hora(hora_inicio) or not validar_hora(hora_fin):
        print('[polling] Formato de horario erróneo recibido del servidor.')
        return
        
    ahora = datetime.datetime.now()
    inicio, fin = build_horario(hora_inicio, hora_fin, ahora)
    
    if estado == 'activa' and not jornada_activa:
        if ahora < inicio:
            print(f"[polling] Jornada {jornada_id} aún no inicia. Comienza a las {hora_inicio}.")
            return
        if ahora >= fin:
            print(f"[polling] Jornada {jornada_id} ya finalizó según el horario {hora_inicio} - {hora_fin}.")
            return
        if jornada_actual_id and jornada_actual_id == jornada_id:
            print('[polling] Ya existe una jornada activa con el mismo ID, evitando doble inicio.')
            return
            
        print(f"\n[polling] Jornada {jornada_id} ACTIVADA")
        print(f"[polling] Horario: {hora_inicio} - {hora_fin}")
        print(f"[polling] Apps permitidas: {', '.join(apps) if apps else 'Ninguna'}")
        
        iniciar_monitoreo(jornada_id, apps, inicio, fin)
        return
        
    if estado != 'activa' and jornada_activa:
        print(f"\n[polling] Jornada {jornada_actual_id} finalizada por el servidor.")
        finalizar_jornada('servidor')
        return
        
    if estado == 'activa' and jornada_activa and jornada_id == jornada_actual_id:
        if ahora >= horario_fin:
            finalizar_jornada('horario')
            return
        ident = get_identidad()
        enviar_ping(ident['windowsUsername'], jornada_actual_id)

def main():
    identidad = get_identidad()
    
    print('─────────────────────────────────────────')
    print(' Agente de Monitoreo Remoto (Python Version)')
    print('─────────────────────────────────────────')
    print(f" Usuario  : {identidad['windowsUsername']}")
    print(f" Equipo   : {identidad['nombreEquipo']}")
    print(f" AgentID  : {identidad['agentUuid']}")
    print(f" Servidor : {config.SERVER_URL}")
    print('─────────────────────────────────────────')
    print(' Estado   : ESPERANDO JORNADA...')
    print('')

    jornada_pendiente = db.get_state('jornada_activa_id')
    reporte_pendiente = db.get_state('reporte_enviado')
    
    if jornada_pendiente and reporte_pendiente == '0':
        t = threading.Timer(5.0, reintentar_reportes_pendientes)
        t.daemon = True
        t.start()
        
    polling_agent.start(identidad['windowsUsername'], manejar_estado)
    
    try:
        # Loop para mantener vivo el hilo principal
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n[agente] Detenido por el usuario.")
        polling_agent.stop()
        sys.exit(0)

if __name__ == '__main__':
    main()
