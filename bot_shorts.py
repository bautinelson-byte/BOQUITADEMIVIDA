#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Bot de Telegram -> YouTube Shorts
==================================

Tu amiga le manda un video al bot por Telegram y escribe el PIE
(descripción/título) como texto del mensaje. El bot lo sube solo a
YouTube como Short y le responde con el link.

Cómo se usa (para ella):
  1. Abre el chat del bot en Telegram.
  2. Adjunta el video (el TikTok ya listo).
  3. En el mismo mensaje, escribe el pie. Ese texto es el título/descripción.
  4. Espera unos segundos: el bot responde con el link del Short.

Antes de correrlo:
  - pip install -r requirements.txt
  - Configurar el archivo .env (copiar de .env.example)
  - Correr una vez:  python autorizar_youtube.py

Arrancar el bot:
    python bot_shorts.py
"""

import os
import sys
import logging
import tempfile

# ---- Dependencias ----------------------------------------------------
try:
    from dotenv import load_dotenv
    from telegram import Update
    from telegram.ext import (
        Application,
        MessageHandler,
        CommandHandler,
        ContextTypes,
        filters,
    )
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
except ImportError:
    print("⚠️  Faltan paquetes. Instalalos con:")
    print("    pip install -r requirements.txt")
    sys.exit(1)

# ---- Configuración ---------------------------------------------------
load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
YOUTUBE_PRIVACY = os.getenv("YOUTUBE_PRIVACY", "public").strip()
YOUTUBE_CATEGORY_ID = os.getenv("YOUTUBE_CATEGORY_ID", "22").strip()

# IDs de Telegram autorizados. Vacío = cualquiera puede usar el bot.
_ids_raw = os.getenv("TELEGRAM_ALLOWED_IDS", "").strip()
ALLOWED_IDS = {int(x) for x in _ids_raw.split(",") if x.strip().isdigit()}

TOKEN_FILE = "token.json"
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]

# Título máximo permitido por YouTube
MAX_TITULO = 100

logging.basicConfig(
    format="%(asctime)s  %(levelname)s  %(message)s",
    level=logging.INFO,
)
log = logging.getLogger("bot_shorts")


# ---- YouTube ---------------------------------------------------------
def _cargar_credenciales():
    """Carga el token de YouTube guardado y lo renueva si hace falta."""
    if not os.path.exists(TOKEN_FILE):
        raise FileNotFoundError(
            "No existe 'token.json'. Corré primero:  python autorizar_youtube.py"
        )
    creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)
    if not creds.valid:
        if creds.expired and creds.refresh_token:
            creds.refresh(Request())
            with open(TOKEN_FILE, "w", encoding="utf-8") as f:
                f.write(creds.to_json())
        else:
            raise RuntimeError(
                "El permiso de YouTube venció. Volvé a correr: python autorizar_youtube.py"
            )
    return creds


def _armar_titulo_y_descripcion(pie: str):
    """
    A partir del pie que escribió tu amiga arma:
      - título: la primera línea (recortada a 100 chars), con #Shorts
      - descripción: el pie completo, asegurando que tenga #Shorts
    El hashtag #Shorts es lo que le dice a YouTube que es un Short.
    """
    pie = (pie or "").strip()
    if not pie:
        pie = "Nuevo video 🎬"

    primera_linea = pie.splitlines()[0].strip()

    titulo = primera_linea
    if "#shorts" not in titulo.lower():
        # Dejamos lugar para " #Shorts" sin pasarnos del límite
        titulo = titulo[: MAX_TITULO - 8].rstrip() + " #Shorts"
    else:
        titulo = titulo[:MAX_TITULO]

    descripcion = pie
    if "#shorts" not in descripcion.lower():
        descripcion = descripcion + "\n\n#Shorts"

    return titulo, descripcion


def subir_a_youtube(ruta_video: str, pie: str) -> str:
    """Sube el video a YouTube como Short y devuelve la URL."""
    creds = _cargar_credenciales()
    youtube = build("youtube", "v3", credentials=creds)

    titulo, descripcion = _armar_titulo_y_descripcion(pie)

    body = {
        "snippet": {
            "title": titulo,
            "description": descripcion,
            "categoryId": YOUTUBE_CATEGORY_ID,
        },
        "status": {
            "privacyStatus": YOUTUBE_PRIVACY,
            "selfDeclaredMadeForKids": False,
        },
    }

    media = MediaFileUpload(ruta_video, chunksize=-1, resumable=True)
    peticion = youtube.videos().insert(
        part="snippet,status",
        body=body,
        media_body=media,
    )

    log.info("Subiendo a YouTube: %s", titulo)
    respuesta = peticion.execute()
    video_id = respuesta["id"]
    return f"https://youtube.com/shorts/{video_id}"


# ---- Handlers de Telegram -------------------------------------------
def _autorizado(update: Update) -> bool:
    if not ALLOWED_IDS:
        return True  # sin lista => abierto
    user = update.effective_user
    return bool(user and user.id in ALLOWED_IDS)


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "¡Hola! 👋 Soy el bot que sube tus videos a YouTube Shorts.\n\n"
        "Es re fácil:\n"
        "1️⃣ Mandame el video (adjuntalo).\n"
        "2️⃣ En el mismo mensaje escribí el pie (será el título y la descripción).\n"
        "3️⃣ Espera unos segundos y te paso el link del Short. 🎬\n\n"
        "Tip: para que salga bien como Short, mandá videos verticales de hasta 3 minutos."
    )


async def cmd_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Muestra el ID de Telegram, útil para configurar TELEGRAM_ALLOWED_IDS."""
    await update.message.reply_text(f"Tu ID de Telegram es: {update.effective_user.id}")


async def recibir_video(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Recibe un video, lo descarga y lo sube a YouTube."""
    if not _autorizado(update):
        await update.message.reply_text(
            "🚫 No estás autorizado a usar este bot.\n"
            "Pedile al dueño que agregue tu ID (mandá /id para verlo)."
        )
        return

    mensaje = update.message

    # El video puede venir como "video" o como "documento" (según cómo lo mande)
    archivo = mensaje.video or mensaje.document
    if archivo is None:
        await mensaje.reply_text(
            "Mandame un *video* adjunto y escribí el pie en el mismo mensaje 🙂",
            parse_mode="Markdown",
        )
        return

    # El pie es el caption del mensaje (o el texto suelto si lo mandó aparte)
    pie = (mensaje.caption or "").strip()

    aviso = await mensaje.reply_text("⏳ Recibí el video, lo estoy subiendo a YouTube...")

    ruta_tmp = None
    try:
        # Descargar el archivo desde Telegram
        tg_file = await context.bot.get_file(archivo.file_id)
        sufijo = ".mp4"
        if getattr(archivo, "file_name", None) and "." in archivo.file_name:
            sufijo = "." + archivo.file_name.rsplit(".", 1)[-1]

        fd, ruta_tmp = tempfile.mkstemp(suffix=sufijo, prefix="short_")
        os.close(fd)
        await tg_file.download_to_drive(ruta_tmp)
        log.info("Video descargado en %s", ruta_tmp)

        # Subir a YouTube
        url = subir_a_youtube(ruta_tmp, pie)

        await aviso.edit_text(f"✅ ¡Subido! Acá está tu Short:\n{url}")

    except Exception as e:
        log.exception("Error subiendo el video")
        mensaje_error = str(e)
        # Mensaje amable para el error más común (límite de 20 MB del Bot API)
        if "File is too big" in mensaje_error or "file is too big" in mensaje_error:
            mensaje_error = (
                "El video pesa demasiado para mandarlo por bot (límite de 20 MB de Telegram). "
                "Probá comprimirlo un poco, o mirá en el README cómo levantar videos grandes."
            )
        await aviso.edit_text(f"❌ Uy, hubo un problema:\n{mensaje_error}")
    finally:
        if ruta_tmp and os.path.exists(ruta_tmp):
            os.remove(ruta_tmp)


def main():
    if not TELEGRAM_BOT_TOKEN:
        print("❌ Falta TELEGRAM_BOT_TOKEN. Configurá el archivo .env (ver .env.example).")
        sys.exit(1)

    # Verificar que ya esté autorizado YouTube antes de arrancar
    if not os.path.exists(TOKEN_FILE):
        print("❌ Falta 'token.json'. Corré primero:  python autorizar_youtube.py")
        sys.exit(1)

    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("id", cmd_id))
    # Cualquier video o documento de video dispara la subida
    app.add_handler(
        MessageHandler(
            filters.VIDEO | filters.Document.VIDEO,
            recibir_video,
        )
    )

    print("🤖 Bot en marcha. Mandale un video por Telegram. (Ctrl+C para parar)")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
