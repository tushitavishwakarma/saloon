import os
from datetime import date, datetime
from typing import List, Optional
from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from database import init_db, get_db, seed_services, DailyEntry, EntryService, Service
from auth import get_current_user
from excel_export import update_excel, EXCEL_PATH

# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------
app = FastAPI(title="Saloon Profit Tracker")

STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
os.makedirs(STATIC_DIR, exist_ok=True)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.on_event("startup")
def startup():
    init_db()
    db = next(get_db())
    try:
        seed_services(db)
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Pydantic schemas
# ---------------------------------------------------------------------------

class ServiceItem(BaseModel):
    service_name: str
    quantity: int = 1
    unit_price: float
    subtotal: float


class EntryCreate(BaseModel):
    date: str  # YYYY-MM-DD
    services: List[ServiceItem]
    product_cost: float = 0
    staff_cost: float = 0


class EntryUpdate(BaseModel):
    date: Optional[str] = None
    services: Optional[List[ServiceItem]] = None
    product_cost: Optional[float] = None
    staff_cost: Optional[float] = None




# ---------------------------------------------------------------------------
# Services (price list)
# ---------------------------------------------------------------------------
@app.get("/api/services")
def get_services(db: Session = Depends(get_db), user: str = Depends(get_current_user)):
    services = db.query(Service).order_by(Service.category, Service.name).all()
    result = {}
    for s in services:
        if s.category not in result:
            result[s.category] = []
        result[s.category].append({
            "id": s.id,
            "name": s.name,
            "variant": s.variant,
            "price": s.price,
            "display": f"{s.name}" + (f" ({s.variant})" if s.variant else "") + f" — ₹{s.price:g}"
        })
    return result


# ---------------------------------------------------------------------------
# Daily entry CRUD
# ---------------------------------------------------------------------------
@app.post("/api/entry")
def create_entry(data: EntryCreate, db: Session = Depends(get_db), user: str = Depends(get_current_user)):
    entry_date = datetime.strptime(data.date, "%Y-%m-%d").date()

    # Check duplicate
    existing = db.query(DailyEntry).filter(DailyEntry.date == entry_date).first()
    if existing:
        raise HTTPException(status_code=400, detail="Entry for this date already exists. Use edit instead.")

    total_revenue = sum(s.subtotal for s in data.services)
    net_profit = total_revenue - data.product_cost - data.staff_cost

    entry = DailyEntry(
        date=entry_date,
        product_cost=data.product_cost,
        staff_cost=data.staff_cost,
        total_revenue=total_revenue,
        net_profit=net_profit,
    )
    db.add(entry)
    db.flush()

    for s in data.services:
        db.add(EntryService(
            entry_id=entry.id,
            service_name=s.service_name,
            quantity=s.quantity,
            unit_price=s.unit_price,
            subtotal=s.subtotal,
        ))

    db.commit()
    db.refresh(entry)
    update_excel(db)
    return _entry_to_dict(entry)


@app.put("/api/entry/{entry_id}")
def update_entry(entry_id: int, data: EntryUpdate, db: Session = Depends(get_db), user: str = Depends(get_current_user)):
    entry = db.query(DailyEntry).filter(DailyEntry.id == entry_id).first()
    if not entry:
        raise HTTPException(status_code=404, detail="Entry not found")

    if data.date:
        entry.date = datetime.strptime(data.date, "%Y-%m-%d").date()
    if data.product_cost is not None:
        entry.product_cost = data.product_cost
    if data.staff_cost is not None:
        entry.staff_cost = data.staff_cost

    if data.services is not None:
        # Delete old services
        db.query(EntryService).filter(EntryService.entry_id == entry.id).delete()
        for s in data.services:
            db.add(EntryService(
                entry_id=entry.id,
                service_name=s.service_name,
                quantity=s.quantity,
                unit_price=s.unit_price,
                subtotal=s.subtotal,
            ))
        entry.total_revenue = sum(s.subtotal for s in data.services)
    
    entry.net_profit = entry.total_revenue - entry.product_cost - entry.staff_cost
    db.commit()
    db.refresh(entry)
    update_excel(db)
    return _entry_to_dict(entry)


@app.delete("/api/entry/{entry_id}")
def delete_entry(entry_id: int, db: Session = Depends(get_db), user: str = Depends(get_current_user)):
    entry = db.query(DailyEntry).filter(DailyEntry.id == entry_id).first()
    if not entry:
        raise HTTPException(status_code=404, detail="Entry not found")
    db.delete(entry)
    db.commit()
    update_excel(db)
    return {"ok": True}


# ---------------------------------------------------------------------------
# Summary / Dashboard data
# ---------------------------------------------------------------------------
@app.get("/api/summary")
def get_summary(db: Session = Depends(get_db), user: str = Depends(get_current_user)):
    today = date.today()
    today_entry = db.query(DailyEntry).filter(DailyEntry.date == today).first()
    return {
        "today": _entry_to_dict(today_entry) if today_entry else None,
        "today_date": today.isoformat(),
    }


@app.get("/api/summary/{year}/{month}")
def get_monthly_summary(year: int, month: int, db: Session = Depends(get_db), user: str = Depends(get_current_user)):
    from sqlalchemy import extract
    entries = (
        db.query(DailyEntry)
        .filter(
            extract("year", DailyEntry.date) == year,
            extract("month", DailyEntry.date) == month,
        )
        .order_by(DailyEntry.date.asc())
        .all()
    )
    entries_data = [_entry_to_dict(e) for e in entries]
    totals = {
        "total_revenue": sum(e["total_revenue"] for e in entries_data),
        "total_product_cost": sum(e["product_cost"] for e in entries_data),
        "total_staff_cost": sum(e["staff_cost"] for e in entries_data),
        "total_net_profit": sum(e["net_profit"] for e in entries_data),
    }
    return {"entries": entries_data, "totals": totals}


# ---------------------------------------------------------------------------
# Excel download
# ---------------------------------------------------------------------------
@app.get("/api/download/excel")
def download_excel(user: str = Depends(get_current_user)):
    if not os.path.exists(EXCEL_PATH):
        raise HTTPException(status_code=404, detail="Excel file not found. Add an entry first.")
    return FileResponse(
        EXCEL_PATH,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename="saloon_data.xlsx",
    )


# ---------------------------------------------------------------------------
# Serve frontend
# ---------------------------------------------------------------------------
@app.get("/", response_class=HTMLResponse)
def serve_frontend():
    index_path = os.path.join(STATIC_DIR, "index.html")
    with open(index_path, "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _entry_to_dict(entry: DailyEntry) -> dict:
    return {
        "id": entry.id,
        "date": entry.date.isoformat(),
        "services": [
            {
                "service_name": s.service_name,
                "quantity": s.quantity,
                "unit_price": s.unit_price,
                "subtotal": s.subtotal,
            }
            for s in entry.services
        ],
        "product_cost": entry.product_cost,
        "staff_cost": entry.staff_cost,
        "total_revenue": entry.total_revenue,
        "net_profit": entry.net_profit,
    }
