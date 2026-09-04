import sys
import os
import random
import uuid
from datetime import datetime, timedelta

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from app.database import SessionLocal, create_tables
from app.models import Expense, ExpenseStatus, PaymentLog

SAMPLE_DATA = {
    "meals": [
        ("Team Lunch at Italian Bistro", 45.0, 180.0),
        ("Starbucks Coffee & Pastries", 8.5, 24.0),
        ("Client Dinner at Steakhouse", 120.0, 450.0),
        ("Breakfast Meeting with Design Team", 25.0, 65.0),
        ("UberEats Dinner for Overtime Shift", 30.0, 85.0),
        ("Catering for Product Launch Meeting", 200.0, 600.0),
        ("Quick Lunch Sandwich & Drinks", 12.0, 22.0),
        ("After-work Team Drinks & Snacks", 50.0, 160.0),
        ("Sushi Lunch with Project Manager", 35.0, 95.0),
        ("Coffee and Donuts for Sprint Planning", 18.0, 42.0)
    ],
    "transportation": [
        ("Uber Ride to Client Office", 18.0, 55.0),
        ("Airport Taxi for Business Trip", 45.0, 95.0),
        ("Monthly Metro Pass Reimbursement", 80.0, 120.0),
        ("Gas Fill-up for Company Vehicle", 40.0, 75.0),
        ("Downtown Parking Fee for Meeting", 15.0, 35.0),
        ("Lyft Ride from Headquarters to Station", 14.0, 38.0),
        ("Train Ticket to Regional Branch", 35.0, 85.0),
        ("Toll Highway Charges", 6.0, 22.0),
        ("Car Rental for Site Inspection", 75.0, 210.0)
    ],
    "office": [
        ("Ergonomic Keyboard & Mouse Set", 65.0, 180.0),
        ("Dual-Monitor Desk Mount Arm", 45.0, 95.0),
        ("Printer Ink Cartridges & Paper Box", 55.0, 140.0),
        ("Standing Desk Anti-fatigue Mat", 35.0, 70.0),
        ("Whiteboard Markers & Office Stationery", 20.0, 48.0),
        ("Noise-Canceling Wireless Headset", 110.0, 280.0),
        ("USB-C Hub and Adapter Cables", 30.0, 75.0),
        ("Notebooks and Desk Organizers", 15.0, 38.0),
        ("Office Coffee Machine Cleaning Supplies", 25.0, 50.0)
    ],
    "travel": [
        ("Roundtrip Flight to Tech Conference", 320.0, 850.0),
        ("Hilton Hotel Booking (2 Nights)", 240.0, 560.0),
        ("Baggage Fees & Airport Surcharges", 35.0, 70.0),
        ("Interstate Train Fare for Client Pitch", 95.0, 220.0),
        ("Travel Insurance for International Trip", 45.0, 110.0),
        ("Marriott Hotel Stay for Annual Summit", 310.0, 720.0),
        ("Flight Rescheduling Fee", 50.0, 150.0)
    ],
    "entertainment": [
        ("Team Building Escape Room Tickets", 120.0, 280.0),
        ("Client Entertainment & Golf Club", 180.0, 420.0),
        ("Bowling Night for Engineering Team", 90.0, 210.0),
        ("Movie Night Tickets for Social Committee", 60.0, 140.0),
        ("Museum & Exhibition Tickets for Design Research", 40.0, 90.0),
        ("Annual Summer Picnic Supplies & Games", 150.0, 380.0)
    ],
    "other": [
        ("AWS Monthly Cloud Infrastructure", 85.0, 340.0),
        ("GitHub Enterprise Subscription", 42.0, 120.0),
        ("Figma Professional Team License", 36.0, 108.0),
        ("Zoom Video Conferencing Plan", 20.0, 40.0),
        ("Domain Name Annual Renewal", 15.0, 55.0),
        ("Postal & Courier Shipping for Equipment", 18.0, 65.0),
        ("SSL Certificate Security Renewal", 50.0, 120.0),
        ("Books and Learning Materials for Library", 35.0, 90.0)
    ]
}

def seed_expenses(count=500):
    create_tables()
    db = SessionLocal()
    
    print(f"[*] Generating {count} realistic fake expenses...")
    
    now = datetime.utcnow()
    statuses = [
        ExpenseStatus.PAID,
        ExpenseStatus.PENDING,
        ExpenseStatus.REIMBURSED,
        ExpenseStatus.REJECTED
    ]
    status_weights = [0.65, 0.20, 0.10, 0.05]
    
    categories = list(SAMPLE_DATA.keys())
    category_weights = [0.30, 0.20, 0.20, 0.12, 0.08, 0.10]
    
    expenses_to_add = []
    
    for i in range(count):
        # Pick category
        cat = random.choices(categories, weights=category_weights)[0]
        template, min_amt, max_amt = random.choice(SAMPLE_DATA[cat])
        
        # Random amount with realistic cents
        amount = round(random.uniform(min_amt, max_amt), 2)
        
        # Pick status
        status = random.choices(statuses, weights=status_weights)[0]
        
        # Distribute dates: more recent transactions (last 7-14 days), spanning back 90 days
        if random.random() < 0.4:
            days_ago = random.randint(0, 7)
        elif random.random() < 0.7:
            days_ago = random.randint(8, 30)
        else:
            days_ago = random.randint(31, 90)
            
        hours_ago = random.randint(0, 23)
        minutes_ago = random.randint(0, 59)
        created_at = now - timedelta(days=days_ago, hours=hours_ago, minutes=minutes_ago)
        
        # Simulated OCR data for ~25% of records
        ocr_data = None
        if random.random() < 0.25:
            merchant_name = template.split(" at ")[-1].split(" for ")[-1].split(" with ")[0]
            ocr_data = {
                "merchant": merchant_name,
                "date": created_at.strftime("%Y-%m-%d"),
                "total": amount,
                "items": [
                    {"name": f"{cat.capitalize()} item", "price": f"${round(amount * 0.7, 2)}", "quantity": 1},
                    {"name": "Service Fee / Tax", "price": f"${round(amount * 0.3, 2)}", "quantity": 1}
                ],
                "ocr_text": f"STORE: {merchant_name}\nDATE: {created_at.strftime('%Y-%m-%d')}\nTOTAL: ${amount:.2f}\nSTATUS: APPROVED"
            }
            
        expense = Expense(
            id=str(uuid.uuid4()),
            employee_id=str(uuid.uuid4()),
            amount=amount,
            category=cat,
            description=template,
            receipt_url=None,
            ocr_data=ocr_data,
            status=status,
            created_at=created_at,
            updated_at=created_at
        )
        expenses_to_add.append(expense)
        
    db.bulk_save_objects(expenses_to_add)
    db.commit()
    
    total_in_db = db.query(Expense).count()
    print(f"[OK] Successfully added {len(expenses_to_add)} expenses! Total in database: {total_in_db}")
    db.close()

if __name__ == "__main__":
    count = 500
    if len(sys.argv) > 1:
        try:
            count = int(sys.argv[1])
        except ValueError:
            pass
    seed_expenses(count)