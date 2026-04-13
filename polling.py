import threading
import config
from api import consultar_estado

class PollingAgent:
    def __init__(self):
        self.windows_username = None
        self.on_estado = None
        self.timer = None
        self.backoff_ms = config.POLLING_INTERVALO_SEG * 1000
        self.offline = False
        self.active = False

    def schedule_next(self, delay_ms):
        if self.timer:
            self.timer.cancel()
        if self.active:
            self.timer = threading.Timer(delay_ms / 1000.0, self.tick)
            # Daemon threads exit automáticamente cuando main finaliza
            self.timer.daemon = True 
            self.timer.start()

    def tick(self):
        if not self.active:
            return

        try:
            estado = consultar_estado(self.windows_username)
            if estado:
                self.offline = False
                self.backoff_ms = config.POLLING_INTERVALO_SEG * 1000
                if self.on_estado:
                    self.on_estado(estado)
            else:
                if not self.offline:
                    print('[polling] Estado OFFLINE. Reduciendo frecuencia de consultas.')
                self.offline = True
                self.backoff_ms = min(self.backoff_ms * 2, 5 * 60 * 1000)
        except Exception as e:
            print(f'[polling] Error inesperado en tick: {e}')
            self.offline = True
            self.backoff_ms = min(self.backoff_ms * 2, 5 * 60 * 1000)
        finally:
            if self.active:
                delay = self.backoff_ms if self.offline else config.POLLING_INTERVALO_SEG * 1000
                self.schedule_next(delay)

    def start(self, windows_username, on_estado):
        self.windows_username = windows_username
        self.on_estado = on_estado
        if self.active:
            return
        self.active = True
        self.backoff_ms = config.POLLING_INTERVALO_SEG * 1000
        self.offline = False
        self.tick()

    def stop(self):
        self.active = False
        if self.timer:
            self.timer.cancel()
            self.timer = None

polling_agent = PollingAgent()
