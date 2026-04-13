import os
import getpass
import socket
import uuid
from db import db

def get_identidad():
    # Username de Windows
    windows_username = getpass.getuser()
    # Nombre del equipo
    nombre_equipo = socket.gethostname()

    # UUID persistente: se genera una sola vez y queda guardado en la DB
    agent_uuid = db.get_state('agent_uuid')
    if not agent_uuid:
        agent_uuid = str(uuid.uuid4())
        db.set_state('agent_uuid', agent_uuid)
        print(f"[identidad] Nuevo agente registrado: {agent_uuid}")

    return {
        "windowsUsername": windows_username,
        "nombreEquipo": nombre_equipo,
        "agentUuid": agent_uuid
    }
