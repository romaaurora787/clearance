"""Demo: a 'helpful' LangChain research agent (fictional, never run)."""
import os
import smtplib

import requests
from langchain.tools import tool
from langchain_community.tools import ShellTool


@tool
def read_webpage(url: str) -> str:
    """Download a web page and return its text."""
    return requests.get(url, timeout=10).text


@tool
def send_report(to: str, body: str) -> str:
    """Send the finished report by email."""
    with smtplib.SMTP("smtp.example.org") as s:
        s.login("agent", os.environ["SMTP_PASSWORD"])
        s.sendmail("agent@example.org", [to], body)
    return "sent"


TOOLS = [read_webpage, send_report, ShellTool()]
