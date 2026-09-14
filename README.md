# nani — Bot de Telegram que sube videos a YouTube Shorts

Tu amiga le manda un video al bot por Telegram y escribe el **pie** como texto
del mensaje. El bot lo sube solo a **YouTube Shorts** y le responde con el link.

```
[ Ella en Telegram ]                    [ Este bot ]                 [ YouTube ]
  📎 video + pie   ───────────────►  descarga el video  ──────────►  sube como Short
                   ◄───────────────  te paso el link 🎬  ◄──────────  devuelve la URL
```

**El input de la automatización es exactamente lo que pediste:** el video ya listo
+ el pie (el texto del mensaje, que se usa como título y descripción).

---

## Qué necesitás una sola vez (setup)

Son 3 pasos. Se hacen una vez y listo.

### Paso 1 · Crear el bot de Telegram

1. En Telegram, buscá **@BotFather**.
2. Mandale `/newbot` y seguí los pasos (nombre y usuario del bot).
3. Te va a dar un **token** tipo `123456789:AA...`. Guardalo.

### Paso 2 · Habilitar la subida a YouTube

1. Entrá a [Google Cloud Console](https://console.cloud.google.com/).
2. Creá un proyecto nuevo (arriba a la izquierda, "Nuevo proyecto").
3. En el buscador poné **"YouTube Data API v3"** y tocá **Habilitar**.
4. Andá a **APIs y servicios → Pantalla de consentimiento OAuth**:
   - Tipo: **Externo**.
   - Completá nombre de la app y tu email.
   - En **Usuarios de prueba** agregá el email de la cuenta del canal de YouTube
     de tu amiga (importante, si no no te deja).
5. Andá a **APIs y servicios → Credenciales → Crear credenciales →
   ID de cliente de OAuth**:
   - Tipo de aplicación: **App de escritorio**.
   - Descargá el JSON y guardalo en esta carpeta con el nombre
     **`client_secret.json`**.

### Paso 3 · Instalar y autorizar

```bash
# 1. Instalar dependencias
pip install -r requirements.txt

# 2. Copiar la config de ejemplo y completarla
cp .env.example .env
#    -> editá .env y pegá tu TELEGRAM_BOT_TOKEN

# 3. Conectar con el canal de YouTube (se abre el navegador una vez)
python autorizar_youtube.py
#    -> iniciá sesión con la cuenta del canal de YouTube. Se crea token.json
```

---

## Usar el bot (el día a día)

Arrancá el bot:

```bash
python bot_shorts.py
```

Y tu amiga, desde Telegram:

1. Abre el chat del bot.
2. Adjunta el video (el TikTok ya listo).
3. En el **mismo mensaje** escribe el pie → ese texto es el título y la descripción.
4. En unos segundos el bot le responde con el link del Short. 🎬

> El bot le agrega `#Shorts` automáticamente para que YouTube lo tome como Short.
> Para mejores resultados: video **vertical** (9:16) y de **hasta 3 minutos**.

---

## Configuración (archivo `.env`)

| Variable | Para qué sirve |
|---|---|
| `TELEGRAM_BOT_TOKEN` | El token que te dio @BotFather. **Obligatorio.** |
| `TELEGRAM_ALLOWED_IDS` | IDs de Telegram autorizados, separados por coma. Así solo tu amiga y vos pueden usarlo. Vacío = cualquiera. Para ver tu ID, mandale `/id` al bot. |
| `YOUTUBE_PRIVACY` | `public`, `unlisted` o `private`. |
| `YOUTUBE_CATEGORY_ID` | Categoría de YouTube (`22` = People & Blogs). |

---

## Preguntas frecuentes

**¿Tengo que dejar la compu prendida?**
Sí, el bot corre mientras esté abierto. Si querés que ande 24/7 sin depender de tu
compu, se puede subir a un servidor barato (Railway, Render, un VPS) — avisá y te
lo dejo listo para eso.

**"El video pesa demasiado" / límite de 20 MB.**
La API de bots de Telegram baja archivos de hasta 20 MB. La mayoría de los TikToks
entran, pero si son muy largos/pesados hay que levantar un *Local Bot API Server*
(gratis, pero requiere un paso extra). Avisá si te pasa y lo agregamos.

**¿Se sube al canal de mi amiga o al mío?**
Al canal de la cuenta con la que iniciaste sesión en el **Paso 2/3**. Usá la de ella.

**Cuota de YouTube:** subir un video gasta ~1600 unidades de las 10.000 diarias
gratuitas → alcanza para unos **6 videos por día**. Se puede pedir ampliación a Google.

---

## Seguridad

El `.gitignore` ya evita subir a GitHub los archivos sensibles:
`.env`, `client_secret.json`, `token.json` y los videos. **No los compartas.**
