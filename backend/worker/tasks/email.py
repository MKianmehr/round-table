# ruff: noqa: ERA001
# import logging

# from worker.celery_app import celery_app

# logger = logging.getLogger(__name__)


# @celery_app.task(name="send_email")
# def send_email(to: str, subject: str, body: str) -> dict:
#     """Placeholder email task. Replace with actual SMTP/SendGrid/SES integration."""
#     logger.info("Sending email to=%s subject=%s", to, subject)
#     # TODO: implement actual email sending
#     return {"status": "sent", "to": to, "subject": subject}
