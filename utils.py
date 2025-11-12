from typing import Dict, Tuple
import os
from aiosmtplib import SMTP
from email.message import EmailMessage
from dotenv import load_dotenv

load_dotenv()
DENOMINATIONS = [500, 50, 20, 10, 5, 2, 1]

SMTP_HOST = os.getenv("SMTP_HOST")
SMTP_PORT = int(os.getenv("SMTP_PORT") or 0) if os.getenv("SMTP_PORT") else None
SMTP_USER = os.getenv("SMTP_USER")
SMTP_PASS = os.getenv("SMTP_PASS")
FROM_EMAIL = os.getenv("FROM_EMAIL", "admin@shop.com")

def compute_line_price(unit_price: float, tax_pct: float, qty: int) -> float:
    taxed = unit_price * (1 + tax_pct / 100.0)
    return round(taxed * qty, 2)

def compute_change_denominations(change_amount: int, shop_denoms: Dict[int, int], denominations=None) -> Tuple[Dict[int, int], int]:
    if denominations is None:
        denominations = DENOMINATIONS
    remaining = int(round(change_amount))
    result = {}
    for d in denominations:
        if remaining <= 0:
            break
        available = shop_denoms.get(d, 0)
        need = remaining // d
        give = min(need, available)
        if give > 0:
            result[d] = give
            remaining -= give * d
    return result, remaining

def calculate_tax_breakdown(unit_price: float, tax_pct: float, qty: int):
    subtotal = unit_price * qty
    tax_amt = subtotal * (tax_pct / 100)
    total = subtotal + tax_amt
    return round(subtotal, 2), round(tax_amt, 2), round(total, 2)

async def send_invoice_email_async(to_email: str, subject: str, html_body: str):
    if not SMTP_HOST:
        print("SMTP not configured — Invoice email printed to console instead:")
        print("To:", to_email)
        print("Subject:", subject)
        print(html_body)
        return
    message = EmailMessage()
    message["From"] = FROM_EMAIL
    message["To"] = to_email
    message["Subject"] = subject
    message.set_content("This is an HTML invoice. Open it in an HTML-compatible client.")
    message.add_alternative(html_body, subtype="html")

    smtp = SMTP(hostname=SMTP_HOST, port=SMTP_PORT, start_tls=True)
    await smtp.connect()
    await smtp.starttls()
    if SMTP_USER and SMTP_PASS:
        await smtp.login(SMTP_USER, SMTP_PASS)
    await smtp.send_message(message)
    await smtp.quit()
