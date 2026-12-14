import os
from smtplib import SMTPException
from urllib.parse import urlsplit

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.core.mail import EmailMessage, get_connection

from .models import SMTPSettings


def send_account_link(request, email, subject, instructions, path):
    config = SMTPSettings.objects.filter(pk=1).first()
    if config:
        password = os.environ.get("SMTP_PASSWORD")
        if not password:
            raise ImproperlyConfigured("SMTP_PASSWORD is missing.")
        connection = get_connection(
            "django.core.mail.backends.smtp.EmailBackend", host=config.host, port=config.port,
            username=config.username, password=password, timeout=10,
            use_ssl=config.encryption == SMTPSettings.Encryption.SSL,
            use_tls=config.encryption == SMTPSettings.Encryption.STARTTLS,
        )
        sender = config.sender
    elif settings.DEBUG:
        connection = get_connection("django.core.mail.backends.console.EmailBackend")
        sender = None
    else:
        raise ImproperlyConfigured("SMTP settings are missing.")

    url = request.build_absolute_uri(path)
    if config and config.public_url:
        origin = urlsplit(config.public_url)
        url = f"{origin.scheme}://{origin.netloc}{path}"
    sent = EmailMessage(
        subject, f"{instructions}\n\n{url}\n\nЕсли вы не запрашивали это письмо, его можно игнорировать.",
        sender, [email], connection=connection,
    ).send()
    if sent != 1:
        raise SMTPException("Account mail was not accepted for sending.")
