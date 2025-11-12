# FastAPI Billing System (Interview Task)

**Tech Stack:** Python | FastAPI | SQLModel | SQLite/PSQL | HTML (Jinja2) | Async Email

## Overview
This project implements the Billing System task:
- Product model with stock, price, tax.
- Billing page to add products dynamically and collect denominations.
- Generate bill, calculate totals, compute change denominations.
- Send invoice to customer email asynchronously.
- View previous purchases and details.

## Requirements
- Python 3.10+
- Install dependencies:
  ```
  pip install -r requirements.txt
  ```
  
## Configuration
Create a `.env` file in project root (optional). Available settings:
```
DATABASE_URL=sqlite:///./billing.db
SMTP_HOST=
SMTP_PORT=
SMTP_USER=
SMTP_PASS=
FROM_EMAIL=admin@shop.com
```
If SMTP not configured, the invoice will be printed to console (safe fallback).

## Initialize DB & Seed products
Run:
```
python seed.py
```
This creates `billing.db` and seeds sample products.

## Run server
```
uvicorn main:app --reload
```
Open http://127.0.0.1:8000/ in browser.

## Pages
- `/` — Billing page (create invoice)
- `/invoice/{purchase_id}` — Invoice / receipt page
- `/customers/{email}/purchases` — List previous purchases for a customer
- `/purchases/{purchase_id}` — Purchase details

## Notes / Assumptions
- Denominations used (default): 2000, 500, 200, 100, 50, 20, 10, 5, 1 (configurable in utils).
- Payment currency assumed to be integer-friendly (e.g., INR rupees). The algorithm returns integer counts; fractional change of coins <1 not handled (no paise). If needed, update `DENOMINATIONS` to include decimals.
- Background email uses `aiosmtplib`. If SMTP not configured, email is printed to console instead.
- Basic template/JS used (no fancy CSS) as requested.
