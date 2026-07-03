from fastapi import FastAPI, HTTPException, Query, status, Response
from pydantic import BaseModel, Field
from typing import Optional, List, Literal

app = FastAPI()

desks = [
    {"id": 1, "desk_number": "DSK-A-01", "zone": "Zone A - Quiet Space", "price_per_day": 150000.0, "status": "AVAILABLE"},
    {"id": 2, "desk_number": "DSK-B-02", "zone": "Zone B - Creative", "price_per_day": 200000.0, "status": "AVAILABLE"},
    {"id": 3, "desk_number": "DSK-C-03", "zone": "Zone C - Panoramic", "price_per_day": 250000.0, "status": "MAINTENANCE"}
]

bookings = [
    {
        "id": 1,
        "desk_id": 1,
        "customer_name": "Nguyen Van A",
        "booking_date": "2026-07-01",
        "payment_status": "PAID"
    }
]

class DeskSchema(BaseModel):
    desk_number: str = Field(..., min_length=1)
    zone: str = Field(..., min_length=1)
    price_per_day: float = Field(..., gt=0)
    status: Literal["AVAILABLE", "UNAVAILABLE", "MAINTENANCE"]

class BookingCreate(BaseModel):
    desk_id: int
    customer_name: str = Field(..., min_length=1)
    booking_date: str
    payment_status: Literal["PENDING", "PAID", "CANCELLED"]

@app.get("/desks")
def get_desks(
    zone_keyword: Optional[str] = Query(None),
    max_price: Optional[float] = Query(None),
    status: Optional[str] = Query(None)
):
    results = desks
    if zone_keyword:
        results = [d for d in results if zone_keyword.lower() in d["zone"].lower()]
    if max_price is not None:
        results = [d for d in results if d["price_per_day"] <= max_price]
    if status:
        results = [d for d in results if d["status"] == status]
    return results

@app.post("/desks", status_code=201)
def create_desk(desk_in: DeskSchema):
    if any(d["desk_number"] == desk_in.desk_number for d in desks):
        raise HTTPException(status_code=400, detail="Số bàn làm việc đã tồn tại trên hệ thống")
    
    new_id = max([d["id"] for d in desks], default=0) + 1
    new_desk = {"id": new_id, **desk_in.dict()}
    desks.append(new_desk)
    return new_desk

@app.get("/desks/{desk_id}")
def get_desk(desk_id: int):
    desk = next((d for d in desks if d["id"] == desk_id), None)
    if not desk:
        raise HTTPException(status_code=404, detail="Không tìm thấy bàn làm việc")
    return desk

@app.put("/desks/{desk_id}")
def update_desk(desk_id: int, desk_in: DeskSchema):
    desk = next((d for d in desks if d["id"] == desk_id), None)
    if not desk:
        raise HTTPException(status_code=404, detail="Không tìm thấy bàn làm việc")
    
    if any(d["desk_number"] == desk_in.desk_number and d["id"] != desk_id for d in desks):
        raise HTTPException(status_code=400, detail="Số bàn làm việc đã tồn tại trên hệ thống")
        
    desk.update(desk_in.dict())
    return desk

@app.delete("/desks/{desk_id}", status_code=204)
def delete_desk(desk_id: int):
    global desks
    desk_exists = any(d for d in desks if d["id"] == desk_id)
    if not desk_exists:
        raise HTTPException(status_code=404, detail="Không tìm thấy bàn làm việc")
    
    desks = [d for d in desks if d["id"] != desk_id]
    return Response(status_code=status.HTTP_204_NO_CONTENT)

@app.get("/bookings")
def get_all_bookings():
    return bookings

@app.post("/bookings", status_code=201)
def create_booking(book_in: BookingCreate):
    desk = next((d for d in desks if d["id"] == book_in.desk_id), None)
    if not desk:
        raise HTTPException(status_code=404, detail="Không tìm thấy bàn làm việc")

    if desk["status"] != "AVAILABLE":
        raise HTTPException(
            status_code=400, 
            detail=f"Bàn làm việc hiện không sẵn sàng để đặt (Trạng thái: {desk['status']})"
        )

    is_booked = any(
        b for b in bookings 
        if b["desk_id"] == book_in.desk_id 
        and b["booking_date"] == book_in.booking_date
    )
    if is_booked:
        raise HTTPException(
            status_code=400, 
            detail="Bàn này đã được đặt cho ngày bạn chọn"
        )

    new_id = max([b["id"] for b in bookings], default=0) + 1
    new_booking = {"id": new_id, **book_in.dict()}
    bookings.append(new_booking)
    
    return new_booking