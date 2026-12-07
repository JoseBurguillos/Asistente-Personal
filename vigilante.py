import time                              # para "dormir" (esperar) entre revisiones
from datetime import datetime, timedelta # datetime = una fecha con hora; timedelta = una cantidad de tiempo

from db import crear_tablas, marcar_avisada, obtener_tareas_para_avisar

# --- AJUSTES -------------------------------------------------------------
MINUTOS_ANTELACION = 60         
FORMATO = "%Y-%m-%d %H:%M"      
SEGUNDOS_ENTRE_REVISIONES = 60


def enviar_aviso(texto: str) -> None:
    """Envía un aviso al usuario. De momento por consola; luego, por Telegram."""
    print(texto)


def revisar_tareas() -> None:
    """Busca las tareas que empiezan pronto y avisa de cada una."""

    ahora = datetime.now()

    desde = ahora.strftime(FORMATO)

    hasta = (ahora + timedelta(minutes=MINUTOS_ANTELACION)).strftime(FORMATO)


    # Pedimos a la base de datos las tareas entre "" y ""
    for tarea in obtener_tareas_para_avisar(desde, hasta):

        momento = datetime.strptime(f"{tarea['fecha']} {tarea['hora']}", FORMATO)


        minutos = max(0, int((momento - ahora).total_seconds() // 60))

        enviar_aviso(f"{tarea['titulo']} a las {tarea['hora']} (dentro de {minutos} min)")

        marcar_avisada(tarea["id"])
        # ponemos avisada = 1 en la tarea 5 → la próxima vuelta ya no la encontrará


if __name__ == "__main__":
    crear_tablas()  # asegura que la tabla existe y tiene la columna "avisada"
    print(f"Vigilante en marcha. Revisando cada {SEGUNDOS_ENTRE_REVISIONES} s. Ctrl + C para parar.")

    while True:                              # repetir para siempre...
        revisar_tareas()                     # ...mirar la agenda una vez
        time.sleep(SEGUNDOS_ENTRE_REVISIONES)  # ...y dormir 60 segundos