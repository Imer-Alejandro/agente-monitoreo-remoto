import os
import sqlite3

class DB:
    def __init__(self):
        # La DB se guardará en la carpeta AppData Local del usuario en Windows
        self.data_dir = os.path.join(os.environ.get('LOCALAPPDATA', os.path.expanduser('~')), 'AgenteMonitoreo')
        if not os.path.exists(self.data_dir):
            os.makedirs(self.data_dir, exist_ok=True)
            
        self.db_path = os.path.join(self.data_dir, 'agente.db')
        self._init_db()

    def _get_connection(self):
        # Aislamos las conexiones para evitar bloqueos
        conn = sqlite3.connect(self.db_path, timeout=10)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        with self._get_connection() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS estado_local (
                    clave TEXT PRIMARY KEY,
                    valor TEXT
                );
                
                CREATE TABLE IF NOT EXISTS actividad_logs (
                    id            INTEGER PRIMARY KEY AUTOINCREMENT,
                    jornada_id    INTEGER NOT NULL,
                    timestamp     TEXT NOT NULL,
                    app_activa    TEXT,
                    es_requerida  INTEGER NOT NULL DEFAULT 0,
                    activo        INTEGER NOT NULL DEFAULT 0,
                    idle_seg      INTEGER NOT NULL DEFAULT 0
                );
                
                CREATE INDEX IF NOT EXISTS idx_logs_jornada ON actividad_logs(jornada_id);
            """)

    def get_state(self, clave):
        with self._get_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT valor FROM estado_local WHERE clave = ?", (clave,))
            row = cur.fetchone()
            return row['valor'] if row else None

    def set_state(self, clave, valor):
        with self._get_connection() as conn:
            conn.execute("INSERT OR REPLACE INTO estado_local (clave, valor) VALUES (?, ?)", 
                         (clave, str(valor) if valor is not None else None))

    def guardar_log(self, log):
        with self._get_connection() as conn:
            conn.execute("""
                INSERT INTO actividad_logs (jornada_id, timestamp, app_activa, es_requerida, activo, idle_seg)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                log['jornada_id'],
                log['timestamp'],
                log['app_activa'],
                log['es_requerida'],
                log['activo'],
                log['idle_seg']
            ))

    def get_logs_por_jornada(self, jornada_id):
        with self._get_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT * FROM actividad_logs WHERE jornada_id = ?", (jornada_id,))
            return [dict(row) for row in cur.fetchall()]

    def limpiar_logs_jornada(self, jornada_id):
        with self._get_connection() as conn:
            conn.execute("DELETE FROM actividad_logs WHERE jornada_id = ?", (jornada_id,))

# Instancia singleton pre-inicializada
db = DB()
