import os
import time
from datetime import datetime, timedelta
from pathlib import Path

import requests
from dotenv import load_dotenv

from db import crear_tablas, marcar_avisada, obtener_tareas_para_avisar

# --- AJUSTES -------------------------------------------------------------
MINUTOS_ANTELACION = 60          # avisar de lo que empiece en los próximos 60 min
SEGUNDOS_ENTRE_REVISIONES = 60   # mirar la agenda cada 60 s
FORMATO = "%Y-%m-%d %H:%M"       # molde fecha+hora: "2026-12-10 18:30"

# --- SECRETOS (desde el archivo .env, que NO se sube a GitHub) -----------
load_dotenv(Path(__file__).parent / ".env")
TOKEN = os.getenv("TELEGRAM_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")


def enviar_aviso(texto: str) -> bool:
    """Envía un aviso por Telegram. Devuelve True si se ha enviado bien."""
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    try:
        respuesta = requests.post(url, json={"chat_id": CHAT_ID, "text": texto}, timeout=10)
        return respuesta.ok
    except requests.RequestException as error:
        print(f"No se pudo enviar el aviso: {error}")
        return False


def revisar_tareas() -> None:
    """Busca las tareas que empiezan pronto y avisa de cada una."""
    ahora = datetime.now()
    desde = ahora.strftime(FORMATO)
    hasta = (ahora + timedelta(minutes=MINUTOS_ANTELACION)).strftime(FORMATO)

    # Tareas pendientes y sin avisar que empiezan entre "desde" y "hasta"
    for tarea in obtener_tareas_para_avisar(desde, hasta):
        momento = datetime.strptime(f"{tarea['fecha']} {tarea['hora']}", FORMATO)
        minutos = max(0, int((momento - ahora).total_seconds() // 60))

        texto = f"⏰ {tarea['titulo']} a las {tarea['hora']} (dentro de {minutos} min)"

        # Solo la marcamos como avisada si el mensaje ha llegado.
        # Si falla, se reintenta en la siguiente vuelta.
        if enviar_aviso(texto):
            marcar_avisada(tarea["id"])
            print(f"Aviso enviado: {texto}")


if __name__ == "__main__":
    if not TOKEN or not CHAT_ID:
        raise SystemExit("Falta TELEGRAM_TOKEN o TELEGRAM_CHAT_ID en el archivo .env")

    crear_tablas()
    print(f"Vigilante en marcha. Revisando cada {SEGUNDOS_ENTRE_REVISIONES} s. Ctrl + C para parar.")

    while True:
        revisar_tareas()
        time.sleep(SEGUNDOS_ENTRE_REVISIONES)