"""Email the run summary (every test case + result) when a pytest run finishes.

Configured from .env (never put credentials in code):
    EMAIL_TO         comma-separated recipients (required to send)
    EMAIL_SMTP_HOST  e.g. smtp.office365.com / smtp.gmail.com (required)
    EMAIL_SMTP_PORT  default 587 (STARTTLS); 465 = SSL
    EMAIL_USER       SMTP login (optional if the server needs none)
    EMAIL_PASSWORD   SMTP password / app password
    EMAIL_FROM       default = EMAIL_USER
"""
import html
import os
import smtplib
import ssl
from email.message import EmailMessage

from cstore_automation.utils.logger import get_logger

log = get_logger(__name__)

_COLOURS = {"PASSED": "#1a7f37", "FAILED": "#cf222e", "ERROR": "#cf222e", "SKIPPED": "#9a6700"}


def is_configured():
    return bool(os.getenv("EMAIL_TO") and os.getenv("EMAIL_SMTP_HOST"))


def build_message(results, env, duration, report_path=None):
    """results: list of (nodeid, outcome, detail). Returns an EmailMessage (text + HTML)."""
    counts = {}
    for _, outcome, _ in results:
        counts[outcome] = counts.get(outcome, 0) + 1
    summary = ", ".join(f"{n} {k.lower()}" for k, n in sorted(counts.items())) or "no tests ran"
    bad = counts.get("FAILED", 0) + counts.get("ERROR", 0)
    msg = EmailMessage()
    msg["Subject"] = f"[CStore automation] {'FAILED' if bad else 'PASSED'} - {summary} ({env})"
    msg["From"] = os.getenv("EMAIL_FROM") or os.getenv("EMAIL_USER", "")
    msg["To"] = os.getenv("EMAIL_TO")

    mins = f"{int(duration // 60)}m {int(duration % 60)}s"
    lines = [f"Environment: {env}", f"Duration: {mins}", f"Result: {summary}", ""]
    lines += [f"{outcome:8} {nodeid}" + (f"  -- {detail}" if detail else "") for nodeid, outcome, detail in results]
    if report_path:
        lines += ["", f"Report: {report_path}"]
    msg.set_content("\n".join(lines))

    rows = "".join(
        f"<tr><td>{i}</td><td>{html.escape(nodeid)}</td>"
        f"<td style='color:{_COLOURS.get(outcome, '#000')};font-weight:bold'>{outcome}</td>"
        f"<td>{html.escape(detail or '')}</td></tr>"
        for i, (nodeid, outcome, detail) in enumerate(results, 1))
    msg.add_alternative(
        f"<h3>CStore automation: {html.escape(summary)}</h3>"
        f"<p>Environment: <b>{html.escape(env)}</b> &middot; Duration: {mins}</p>"
        "<table border='1' cellpadding='5' cellspacing='0' style='border-collapse:collapse;font-family:Segoe UI,Arial;font-size:13px'>"
        "<tr style='background:#eee'><th>#</th><th>Test case</th><th>Result</th><th>Details</th></tr>"
        f"{rows}</table>"
        + (f"<p>Report: {html.escape(report_path)}</p>" if report_path else ""),
        subtype="html")
    return msg


def send(msg):
    host = os.getenv("EMAIL_SMTP_HOST")
    port = int(os.getenv("EMAIL_SMTP_PORT", "587"))
    user, password = os.getenv("EMAIL_USER"), os.getenv("EMAIL_PASSWORD")
    if not msg["From"]:
        raise ValueError("Set EMAIL_FROM or EMAIL_USER in .env")
    if port == 465:
        server = smtplib.SMTP_SSL(host, port, timeout=60, context=ssl.create_default_context())
    else:
        server = smtplib.SMTP(host, port, timeout=60)
    with server:
        if port != 465:
            server.starttls(context=ssl.create_default_context())
        if user and password:
            try:
                server.login(user, password)
            except smtplib.SMTPServerDisconnected as e:
                # smtplib retries with a second auth method after a 535 and then reports a bare
                # "connection closed", which hides the real cause.
                raise smtplib.SMTPAuthenticationError(
                    535, f"{host} rejected the login for {user!r} (wrong SMTP username/password, "
                         f"or the account/domain is disabled)") from e
        server.send_message(msg)
    log.info("Run summary emailed to %s", msg["To"])
