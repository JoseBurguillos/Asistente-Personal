import os
from pathlib import Path

import requests
from dotenv import load_dotenv
import time

# El .env está en la carpeta de arriba (Asistente-mcp), lo compartimos con el vigilante
load_dotenv(Path(__file__).parent.parent / ".env")
TOKEN = os.getenv("TELEGRAM_TOKEN")
MI_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
API = f"https://api.telegram.org/bot{TOKEN}"

def recibir_mensajes(desde: int) -> list[dict]:
    """Pide a Telegram los mensajes nuevos. Si falla la red, devuelve una lista vacía."""
    try:
        respuesta = requests.get(
            f"{API}/getUpdates", params={"offset": desde, "timeout": 30}, timeout=40
        )
        return respuesta.json()["result"]
    except requests.RequestException as error:
        print(f"Error de red al recibir (reintento en 5 s): {error}")
        time.sleep(5)
        return []


def enviar_mensaje(chat_id: int, texto: str) -> None:
    """Envía un mensaje. Si falla, lo reintenta hasta 3 veces."""
    for intento in range(1, 4):
        try:
            requests.post(f"{API}/sendMessage", json={"chat_id": chat_id, "text": texto}, timeout=10)
            return  # enviado: salimos
        except requests.RequestException as error:
            print(f"Error al enviar (intento {intento}/3): {error}")
            time.sleep(2)
    print("No se pudo enviar el mensaje tras 3 intentos")

if __name__ == "__main__":
    if not TOKEN or not MI_CHAT_ID:
        raise SystemExit("Falta TELEGRAM_TOKEN o TELEGRAM_CHAT_ID en el .env")

    print("Bot en marcha. Escríbele por Telegram. Ctrl + C para parar.")
    siguiente = 0  # id del próximo mensaje que queremos leer

    while True:
        for update in recibir_mensajes(siguiente):
            siguiente = update["update_id"] + 1  # marcamos este mensaje como leído

            mensaje = update.get("message")
            if not mensaje or "text" not in mensaje:
                continue  # no es un mensaje de texto (foto, sticker...): lo ignoramos

            chat_id = mensaje["chat"]["id"]
            texto = mensaje["text"]

            # 🔒 SEGURIDAD: solo te respondo a ti
            if str(chat_id) != MI_CHAT_ID:
                print(f"Mensaje ignorado de un desconocido ({chat_id})")
                continue

            print(f"Recibido: {texto}")
            enviar_mensaje(chat_id, f"Has dicho: {texto}")