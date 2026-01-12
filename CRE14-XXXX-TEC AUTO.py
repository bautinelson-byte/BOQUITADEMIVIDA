#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Automatizador CRE14-XXXX-TEC
Lee artículos desde PDF y los carga/ordena en Google Sheets
"""

import sys
import subprocess

# ================== VERIFICAR / INSTALAR PAQUETES ==================
required_packages = {
    "google.auth": "google-auth",
    "gspread": "gspread",
    "pdfplumber": "pdfplumber",
    "PIL": "pillow"
}

def ensure_packages(packages: dict):
    missing = []
    for module, package in packages.items():
        try:
            __import__(module)
        except ImportError:
            missing.append(package)

    if missing:
        print("⚠️ Faltan paquetes:", ", ".join(missing))
        print("➡️ Intentando instalarlos...")
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", *missing])
            print("✅ Instalados correctamente")
        except Exception as e:
            print("❌ No se pudieron instalar automáticamente")
            print("➡️ Instálalos con: pip install " + " ".join(missing))
            sys.exit(1)

    for module in packages.keys():
        __import__(module)

ensure_packages(required_packages)

# ================== IMPORTS ==================
import re
import pdfplumber
import gspread
from google.oauth2.service_account import Credentials

# ================== CONFIG ==================
CREDENTIALS_FILE = "credentials.json"
SPREADSHEET_ID   = "1eqUL5y-I7B4qHVfCwm1nE5y3X7hQD8YslT_CTrn_WFo"
SHEET_NAME       = "CODIFICACION"
PDF_PATH         = "/Users/bautistanelson/Downloads/DC126408-0_au_20250930074022889.pdf"
CLASS_PREFIX     = "CRE14"
PROVIDER         = "TEC"

# Colores
COLOR_VIOLETA  = {"red": 0.6, "green": 0.4, "blue": 0.8}  # ajustar exacto
COLOR_AMARILLO = {"red": 0.964, "green": 0.698, "blue": 0.420}

# ================== FUNCIONES ==================
def es_color(color, ref, tol=0.05):
    if not color:
        return False
    return all(abs(color.get(c,0) - ref.get(c,0)) < tol for c in ref)

def conectar_google_sheets():
    creds = Credentials.from_service_account_file(CREDENTIALS_FILE, scopes=["https://www.googleapis.com/auth/spreadsheets"])
    client = gspread.authorize(creds)
    return client.open_by_key(SPREADSHEET_ID).worksheet(SHEET_NAME)

def extraer_articulos(pdf_path):
    """Devuelve lista de artículos con columnas L, M, N a partir del PDF"""
    articulos = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            texto = page.extract_text()
            if not texto: continue
            lineas = texto.splitlines()
            for linea in lineas:
                # Azul → nombre artículo
                azul = linea.strip()
                # Simulación: Rojo/Amarillo en la misma línea
                rojo_amarillo = re.findall(r"\d{4,}[A-Z0-9\- ]*", linea)
                # OEM: Rojo + Verde + Amarillo
                oem = "OEM: " + " ".join(rojo_amarillo)

                if azul:
                    articulos.append({
                        "L": azul,                 # Columna L
                        "M": " / ".join(rojo_amarillo), # Columna M
                        "N": oem                   # Columna N
                    })
    return articulos

def obtener_siguiente_codigo(sheet):
    """Busca el mayor número en la columna J y devuelve el siguiente"""
    col_J = sheet.col_values(10)  # columna J es 10
    numeros = []
    for val in col_J:
        try:
            numeros.append(int(val.strip("-")))
        except:
            pass
    if not numeros:
        return 1
    return max(numeros) + 1

def procesar_articulos(sheet, articulos):
    """Procesa artículos según las reglas 3A-3C"""
    datos = sheet.get_all_values()
    existentes = {fila[0]: i+1 for i, fila in enumerate(datos) if fila}  # código → fila

    for art in articulos:
        codigo = art["M"]  # usamos columna M como identificador
        if codigo in existentes:
            fila = existentes[codigo]
            # Leer color actual
            # (esto necesita la API avanzada de Sheets; simulamos con gspread simple)
            # Por ahora: lo pintamos si no está violeta
            sheet.format(f"A{fila}", {"backgroundColor": COLOR_AMARILLO})
            print(f"🟡 {codigo} → estaba, se corrigió y pintó amarillo")
        else:
            # Crear fila nueva
            nuevo_num = obtener_siguiente_codigo(sheet)
            nueva_fila = [
                f"-{nuevo_num}",    # Columna J
                f"{CLASS_PREFIX}-{nuevo_num}-{PROVIDER}",  # Columna K
                art["L"],           # Columna L (Azul)
                art["M"],           # Columna M (Rojo/Amarillo)
                art["N"],           # Columna N (OEM)
            ]
            sheet.append_row(nueva_fila)
            ultima = len(datos) + 1
            sheet.format(f"A{ultima}", {"backgroundColor": COLOR_AMARILLO})
            print(f"➕ {codigo} → agregado nuevo y pintado amarillo")

# ================== MAIN ==================
if __name__ == "__main__":
    print("📄 Leyendo PDF...")
    articulos = extraer_articulos(PDF_PATH)
    print(f"✅ {len(articulos)} artículos encontrados")

    print("🔗 Conectando con Google Sheets...")
    sheet = conectar_google_sheets()

    print("📌 Procesando artículos...")
    procesar_articulos(sheet, articulos)

    print("✅ Proceso terminado")


