#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Autorización de YouTube (se corre UNA SOLA VEZ)
================================================

Este script conecta el bot con el canal de YouTube de tu amiga.

Qué hace:
  1. Abre el navegador para que ella (o vos, con su cuenta) inicie sesión
     en Google y le dé permiso al bot para subir videos a SU canal.
  2. Guarda un archivo "token.json" con ese permiso guardado.

Después de esto, el bot sube videos solo, sin volver a pedir login.

Requisitos previos:
  - Tener el archivo "client_secret.json" en esta misma carpeta
    (se descarga desde Google Cloud Console -> Credenciales -> OAuth).
  - Ver el README.md, sección "Paso 2", para el paso a paso con capturas.

Uso:
    python autorizar_youtube.py
"""

import os
import sys

# ---- Instalar dependencias si faltan --------------------------------
try:
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
except ImportError:
    print("⚠️  Faltan paquetes. Instalalos con:")
    print("    pip install -r requirements.txt")
    sys.exit(1)

# Permiso mínimo necesario: subir videos a YouTube
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]

CLIENT_SECRET_FILE = "client_secret.json"
TOKEN_FILE = "token.json"


def main():
    if not os.path.exists(CLIENT_SECRET_FILE):
        print(f"❌ No encuentro '{CLIENT_SECRET_FILE}' en esta carpeta.")
        print("   Descargalo desde Google Cloud Console (ver README, Paso 2)")
        print("   y guardalo acá con ese nombre exacto.")
        sys.exit(1)

    creds = None
    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)

    if creds and creds.valid:
        print("✅ Ya estás autorizado. El archivo 'token.json' es válido.")
        return

    if creds and creds.expired and creds.refresh_token:
        print("🔄 Renovando el permiso guardado...")
        creds.refresh(Request())
    else:
        print("🌐 Abriendo el navegador para iniciar sesión en Google...")
        print("   IMPORTANTE: iniciá sesión con la cuenta del canal de YouTube")
        print("   donde se van a subir los Shorts.\n")
        flow = InstalledAppFlow.from_client_secrets_file(CLIENT_SECRET_FILE, SCOPES)
        creds = flow.run_local_server(port=0)

    with open(TOKEN_FILE, "w", encoding="utf-8") as f:
        f.write(creds.to_json())

    print(f"\n✅ ¡Listo! Se guardó el permiso en '{TOKEN_FILE}'.")
    print("   Ya podés arrancar el bot con:  python bot_shorts.py")


if __name__ == "__main__":
    main()
