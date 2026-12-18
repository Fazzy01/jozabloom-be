import os
from email.mime.image import MIMEImage

from django.conf import settings
from django.core.mail import EmailMessage
from django.template.loader import render_to_string


class EmailHandler:
    def __init__(
        self, to, subject, message=None, cc=None, bcc=None, reply_to=None, files=None
    ):
        self.subject = subject
        self.to = to
        self.cc = cc
        self.bcc = bcc
        self.reply_to = reply_to
        self.message = message
        self.files = files

        self.email = EmailMessage()
        self.email.to = [x.strip() for x in self.to.split(",")]
        self.email.subject = self.subject
        self.email.from_email = settings.DEFAULT_FROM_EMAIL

        if self.message:
            self.email.body = self.message

        if self.files:
            for file in self.files:
                self.email.attach(file["name"], file["bytes"])

    def html(self, template, context, logos=None):
        """Renders the email body as HTML from a template."""
        self.email.content_subtype = "html"
        self.email.mixed_subtype = "related"
        self.email.body = render_to_string(template, context)
        if logos:
            for logo in logos:
                logo_path = os.path.join(settings.BASE_DIR, "static", "email_images", logo)
                if os.path.exists(logo_path):
                    with open(logo_path, "rb") as fp:
                        msg_header = MIMEImage(fp.read())
                    self.email.attach(msg_header)
                    msg_header.add_header("Content-ID", f"<{logo}>")
        return self

    def send(self):
        if self.cc:
            self.email.cc = [x.strip() for x in self.cc.split(",")]

        if self.bcc:
            self.email.bcc = [x.strip() for x in self.bcc.split(",")]

        if self.reply_to:
            self.email.reply_to = [x.strip() for x in self.reply_to.split(",")]

        return self.email.send(fail_silently=False)
