import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from telegram import Bot
from telegram.error import TelegramError
import asyncio
from config import Config

class NotificationManager:
    def __init__(self):
        self.telegram_token = Config.TELEGRAM_BOT_TOKEN
        self.telegram_chat_id = Config.TELEGRAM_CHAT_ID
        self.smtp_user = Config.SMTP_USER
        self.smtp_password = Config.SMTP_PASSWORD
        self.alert_email = Config.ALERT_EMAIL
    
    async def send_telegram(self, message):
        """Envía notificación por Telegram"""
        if not self.telegram_token or not self.telegram_chat_id:
            return False
        
        try:
            bot = Bot(token=self.telegram_token)
            await bot.send_message(
                chat_id=self.telegram_chat_id,
                text=message,
                parse_mode='HTML'
            )
            return True
        except TelegramError as e:
            print(f"Error Telegram: {e}")
            return False
    
    def send_email(self, subject, body):
        """Envía notificación por email"""
        if not self.smtp_user or not self.smtp_password or not self.alert_email:
            return False
        
        try:
            msg = MIMEMultipart()
            msg['From'] = self.smtp_user
            msg['To'] = self.alert_email
            msg['Subject'] = subject
            
            msg.attach(MIMEText(body, 'html'))
            
            server = smtplib.SMTP(Config.SMTP_SERVER, Config.SMTP_PORT)
            server.starttls()
            server.login(self.smtp_user, self.smtp_password)
            server.send_message(msg)
            server.quit()
            
            return True
        except Exception as e:
            print(f"Error Email: {e}")
            return False
    
    def notify_activation_request(self, app_name, machine_name, username, activation_code, hwid):
        """Notifica nueva solicitud de activación"""
        
        # Mensaje Telegram
        telegram_msg = f"""
🔔 <b>NUEVA SOLICITUD DE ACTIVACIÓN</b>

📱 <b>Aplicación:</b> {app_name}
💻 <b>Equipo:</b> {machine_name}
👤 <b>Usuario:</b> {username}
🔑 <b>Código:</b> <code>{activation_code}</code>
🆔 <b>HWID:</b> <code>{hwid[:20]}...</code>

Para activar, accede al panel de administración.
        """
        
        # Mensaje Email
        email_subject = f"Nueva solicitud: {app_name} en {machine_name}"
        email_body = f"""
        <h2>Nueva Solicitud de Activación</h2>
        <p><strong>Aplicación:</strong> {app_name}</p>
        <p><strong>Equipo:</strong> {machine_name}</p>
        <p><strong>Usuario:</strong> {username}</p>
        <p><strong>Código de activación:</strong> {activation_code}</p>
        <p><strong>HWID:</strong> {hwid}</p>
        <hr>
        <p>Accede al panel de administración para aprobar esta solicitud.</p>
        """
        
        # Enviar ambas notificaciones
        asyncio.run(self.send_telegram(telegram_msg))
        self.send_email(email_subject, email_body)
    
    def notify_unauthorized_attempt(self, app_name, machine_name, username, hwid):
        """Notifica intento de uso no autorizado"""
        
        telegram_msg = f"""
⚠️ <b>INTENTO NO AUTORIZADO</b>

📱 <b>Aplicación:</b> {app_name}
💻 <b>Equipo:</b> {machine_name}
👤 <b>Usuario:</b> {username}
🆔 <b>HWID:</b> <code>{hwid[:20]}...</code>

Este equipo intentó ejecutar la aplicación sin licencia válida.
        """
        
        email_subject = f"⚠️ Intento no autorizado: {app_name}"
        email_body = f"""
        <h2 style="color: red;">Intento de Uso No Autorizado</h2>
        <p><strong>Aplicación:</strong> {app_name}</p>
        <p><strong>Equipo:</strong> {machine_name}</p>
        <p><strong>Usuario:</strong> {username}</p>
        <p><strong>HWID:</strong> {hwid}</p>
        """
        
        asyncio.run(self.send_telegram(telegram_msg))
        self.send_email(email_subject, email_body)
