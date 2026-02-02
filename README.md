# Cryptlan Licensing Server

Sistema de licencias centralizado para aplicaciones Python/PySide6.

## 📋 Descripción

Servidor Flask que proporciona:
- API REST para validación de licencias
- Panel web de administración
- Sistema de notificaciones (Telegram + Email)
- Base de datos PostgreSQL

## 🚀 Despliegue en Render.com

### 1. Preparación

1. Sube este código a un repositorio GitHub
2. Ve a [render.com](https://render.com) y crea cuenta
3. Conecta tu cuenta GitHub con Render

### 2. Crear Web Service

1. Click en **"New +"** → **"Web Service"**
2. Conecta tu repositorio GitHub
3. Configuración:
   - **Name**: `cryptlan-licensing` (o el que prefieras)
   - **Region**: Frankfurt (o más cercana)
   - **Branch**: `main`
   - **Root Directory**: `server`
   - **Runtime**: Python 3
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn app:app`
   - **Plan**: Free

### 3. Crear Base de Datos PostgreSQL

1. En Render dashboard → **"New +"** → **"PostgreSQL"**
2. Configuración:
   - **Name**: `cryptlan-licensing-db`
   - **Database**: `cryptlan_licenses`
   - **User**: `cryptlan_user`
   - **Region**: La misma que el Web Service
   - **Plan**: Free

3. Anota la **Internal Database URL** (empieza con `postgres://`)

### 4. Configurar Variables de Entorno

En tu Web Service → **Environment** → **Add Environment Variable**

**Variables OBLIGATORIAS:**
```
DATABASE_URL = [Internal Database URL de PostgreSQL]
SECRET_KEY = [genera con: python -c "import secrets; print(secrets.token_hex(32))"]
ADMIN_USERNAME = admin
ADMIN_PASSWORD = [tu contraseña segura]
```

**Variables OPCIONALES (notificaciones):**
```
TELEGRAM_BOT_TOKEN = [token de @BotFather]
TELEGRAM_CHAT_ID = [tu chat ID]
SMTP_USER = [tu email Gmail]
SMTP_PASSWORD = [App Password de Gmail]
ALERT_EMAIL = [email donde recibirás alertas]
```

### 5. Deploy

1. Render detectará los cambios y desplegará automáticamente
2. Espera 2-5 minutos
3. Accede a tu URL: `https://cryptlan-licensing.onrender.com`

### 6. Primer Acceso

1. Abre `https://tu-app.onrender.com/login`
2. Usuario: `admin` (o el que configuraste)
3. Contraseña: la que configuraste en `ADMIN_PASSWORD`

## 📊 Endpoints API

### Health Check
```
GET /api/health
```

### Validar Licencia
```
POST /api/validate
Content-Type: application/json

{
  "app_name": "OCR_SSJJ",
  "app_version": "2.3",
  "hwid": "abc123...",
  "machine_name": "PC-OFICINA-01",
  "username": "jsanchez"
}
```

## 🔧 Configuración de Notificaciones

### Telegram Bot

1. Habla con [@BotFather](https://t.me/BotFather)
2. Crea bot: `/newbot`
3. Guarda el token
4. Habla con [@userinfobot](https://t.me/userinfobot) para obtener tu Chat ID

### Gmail SMTP

1. Activa verificación en 2 pasos en tu cuenta Google
2. Ve a: Cuenta Google → Seguridad → Contraseñas de aplicaciones
3. Genera contraseña para "Correo"
4. Usa esa contraseña en `SMTP_PASSWORD`

## 🐛 Troubleshooting

### El servidor no arranca
- Verifica que `DATABASE_URL` esté correctamente configurada
- Revisa los logs en Render dashboard

### La base de datos no se crea
- Verifica conexión entre Web Service y PostgreSQL
- Usa la **Internal Database URL**, no la External

### Las notificaciones no llegan
- Verifica que las variables de entorno estén configuradas
- Comprueba que el bot de Telegram esté activo
- Verifica que el App Password de Gmail sea correcto

## 📝 Notas

- El plan Free de Render "duerme" tras 15 min de inactividad
- Primera petición puede tardar 30-45 segundos
- Configura UptimeRobot para mantenerlo despierto (opcional)

## 🔗 Enlaces Útiles

- [Documentación Render](https://render.com/docs)
- [Flask Documentation](https://flask.palletsprojects.com/)
- [Telegram Bot API](https://core.telegram.org/bots/api)
