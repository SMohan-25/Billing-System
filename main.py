from fastapi import FastAPI, Request, Form, BackgroundTasks
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlmodel import Session, select
from dotenv import load_dotenv
import json
import os
import math
from database import init_db, engine
from models import Product, Customer, Purchase, PurchaseItem
from crud import (
    get_product_by_product_id,
    create_customer_if_not_exists,
    create_purchase,
    list_purchases_for_customer,
    get_purchase_by_id,
)
from utils import (
    compute_change_denominations,
    calculate_tax_breakdown,
    send_invoice_email_async,
    DENOMINATIONS,
)

load_dotenv()
app = FastAPI(title="Billing System")
init_db()
templates = Jinja2Templates(directory="templates")
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/", response_class=HTMLResponse)
def billing_page(request: Request):
    default_denoms = {str(d): 0 for d in DENOMINATIONS}
    return templates.TemplateResponse(
        "billing.html",
        {"request": request, "default_denoms": json.dumps(default_denoms)},
    )

@app.post("/generate", response_class=HTMLResponse)
async def generate_bill(
    request: Request,
    background_tasks: BackgroundTasks,
    email: str = Form(...),
    paid_amount: float = Form(...),
    denominations_json: str = Form(...),
    product_rows_json: str = Form(...),
):
    if not product_rows_json.strip():
        return HTMLResponse("No products added. Please add at least one item.", status_code=400)

    products_input = json.loads(product_rows_json)
    shop_denoms_input = json.loads(denominations_json)
    shop_denoms = {int(k): int(v) for k, v in shop_denoms_input.items()}

    line_items = []
    total_wo_tax = 0
    total_tax = 0

    with Session(engine) as session:
        for row in products_input:
            pid = row.get("product_id")
            qty = int(row.get("quantity", 0))
            if not pid or qty <= 0:
                continue

            prod = get_product_by_product_id(session, pid)
            if not prod:
                continue

            price_without_tax, tax_amount, total_with_tax = calculate_tax_breakdown(
                prod.price, prod.tax_percentage, qty
            )
            total_wo_tax += price_without_tax
            total_tax += tax_amount

            line_items.append(
                {
                    "product": prod,
                    "quantity": qty,
                    "price_without_tax": price_without_tax,
                    "tax_amount": tax_amount,
                    "price_with_tax": total_with_tax,
                }
            )

        if not line_items:
            return HTMLResponse("No valid products found. Check Product IDs.", status_code=400)

        customer = create_customer_if_not_exists(session, email)
        purchase = create_purchase(session, customer, line_items, paid_amount)

        net_price = total_wo_tax + total_tax
        rounded_down_value = math.floor(net_price)
        balance = round(paid_amount - rounded_down_value)

        denominations_allocated, leftover = compute_change_denominations(balance, shop_denoms)

        totals = {
            "total_wo_tax": total_wo_tax,
            "total_tax": total_tax,
            "net_price": net_price,
            "rounded_down": rounded_down_value,
            "balance": balance,
        }

        html = templates.get_template("invoice.html").render(
            {
                "request": request,
                "purchase": {
                    "id": purchase.id,
                    "paid_amount": purchase.paid_amount,
                    "date": purchase.date,
                    "customer_email": customer.email,
                },
                "line_items": line_items,
                "totals": totals,
                "denominations": denominations_allocated,
                "leftover": leftover,
            }
        )

        background_tasks.add_task(send_invoice_email_async, email, f"Invoice #{purchase.id}", html)

    return RedirectResponse(f"/invoice/{purchase.id}", status_code=303)

@app.get("/invoice/{purchase_id}", response_class=HTMLResponse)
def view_invoice(request: Request, purchase_id: int):
    with Session(engine) as session:
        purchase = get_purchase_by_id(session, purchase_id)
        if not purchase:
            return HTMLResponse("Invoice not found.", status_code=404)

        customer_email = purchase.customer.email if purchase.customer else "N/A"

        stmt = select(PurchaseItem).where(PurchaseItem.purchase_id == purchase.id)
        items = session.exec(stmt).all()

        line_items = []
        total_wo_tax = 0
        total_tax = 0

        for it in items:
            prod = session.get(Product, it.product_id)
            price_without_tax, tax_amount, total_with_tax = calculate_tax_breakdown(
                prod.price, prod.tax_percentage, it.quantity
            )
            line_items.append(
                {
                    "product": prod,
                    "quantity": it.quantity,
                    "price_without_tax": price_without_tax,
                    "tax_amount": tax_amount,
                    "price_with_tax": total_with_tax,
                }
            )
            total_wo_tax += price_without_tax
            total_tax += tax_amount

        net_price = total_wo_tax + total_tax
        rounded_down_value = math.floor(net_price)
        balance = round(purchase.paid_amount - rounded_down_value)

        shop_denoms = {500: 5, 50: 5, 20: 5, 10: 5, 5: 5, 2: 5, 1: 5}
        denominations_allocated, leftover = compute_change_denominations(balance, shop_denoms)

    return templates.TemplateResponse(
        "invoice.html",
        {
            "request": request,
            "purchase": {
                "id": purchase.id,
                "paid_amount": purchase.paid_amount,
                "date": purchase.date,
                "customer_email": customer_email,
            },
            "line_items": line_items,
            "totals": {
                "total_wo_tax": total_wo_tax,
                "total_tax": total_tax,
                "net_price": net_price,
                "rounded_down": rounded_down_value,
                "balance": balance,
            },
            "denominations": denominations_allocated,
            "leftover": leftover,
        },
    )

@app.get("/customers/{email}/purchases", response_class=HTMLResponse)
def customer_purchases(request: Request, email: str):
    with Session(engine) as session:
        purchases = list_purchases_for_customer(session, email)
    return templates.TemplateResponse(
        "purchases.html",
        {"request": request, "email": email, "purchases": purchases},
    )

@app.get("/purchases/{purchase_id}", response_class=HTMLResponse)
def purchase_detail(request: Request, purchase_id: int):
    with Session(engine) as session:
        purchase = get_purchase_by_id(session, purchase_id)
        if not purchase:
            return HTMLResponse("Not found", status_code=404)

        stmt = select(PurchaseItem).where(PurchaseItem.purchase_id == purchase.id)
        items = session.exec(stmt).all()

        line_items = []
        for it in items:
            prod = session.get(Product, it.product_id)
            price_without_tax, tax_amount, total_with_tax = calculate_tax_breakdown(
                prod.price, prod.tax_percentage, it.quantity
            )
            line_items.append(
                {
                    "product": prod,
                    "quantity": it.quantity,
                    "price_without_tax": price_without_tax,
                    "tax_amount": tax_amount,
                    "price_with_tax": total_with_tax,
                }
            )

    return templates.TemplateResponse(
        "purchase_detail.html",
        {"request": request, "purchase": purchase, "line_items": line_items},
    )
