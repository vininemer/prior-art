import smtplib
from email.message import EmailMessage

import config


def enviar(destino, assunto, texto):
    msg = EmailMessage()
    msg["From"] = config.REMETENTE
    msg["To"] = destino
    msg["Subject"] = assunto
    msg.set_content(texto)
    with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORTA) as smtp:
        smtp.starttls()
        smtp.send_message(msg)
