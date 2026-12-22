import os
import sys
import re
import json
import random
import base64
import html as html_lib
from urllib.parse import quote
import httpx
import asyncio
from datetime import datetime, timezone
from typing import List, Optional
import smtplib
import ssl
from email.message import EmailMessage
from pydantic import BaseModel
from bson import ObjectId

# Add the directory containing this file to Python's path so local imports work
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from label_generator import generate_custom_label_pdf
import cloudinary_videos

from fastapi import FastAPI, Depends, HTTPException, status, Body, Request, UploadFile, File, Form, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, Response, RedirectResponse, StreamingResponse
from starlette.background import BackgroundTask
from dotenv import load_dotenv

from database import users_collection, products_collection, orders_collection, contacts_collection, coupons_collection, settings_collection, content_collection, inventory_collection, inventory_history_collection, reviews_collection, returns_collection, subscribers_collection, testimonials_collection, cart_events_collection
from schemas import (
    UserCreate, UserResponse, Token, ForgotPasswordRequest, ResetPasswordRequest, ChangePasswordRequest,
    ProductResponse, OrderCreate, OrderResponse,
    ContactCreate, ContactResponse, CouponBase, CouponResponse,
    SettingsBase, SettingsResponse, ContentBlockBase, ContentBlockResponse,
    ProductCreate, ProductUpdate, OrderStatusUpdate,
    InventoryBase, InventoryResponse, InventoryAdjustment, InventoryHistoryItem,
    ReviewCreate, ReviewUpdate, ReviewResponse, SubscriberResponse, BroadcastRequest,
    CartEventCreate, CartEventResponse
)
import schemas
from auth import get_password_hash, verify_password, create_access_token, get_current_user, get_current_user_optional, get_admin_user

env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '.env')
load_dotenv(env_path)
load_dotenv()

app = FastAPI(title="Luscentglow API", version="1.0.0")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Seed Data (Matches frontend/src/data/products.js)
SEED_PRODUCTS = [
    {
        "id": "sunscreen",
        "slug": "sunscreen",
        "name": "Ultra Light Sunscreen SPF 50+",
        "category": "sunscreen",
        "price": 690.0,
        "rating": 4.8,
        "netVolume": "50 mL (1.7 fl oz)",
        "subtitle": "Powerful Protection — Non-Greasy Formula",
        "badge": "SPF 50+ PA++++",
        "themeColor": "brand-accent",
        "keyActives": [
            "2% Niacinamide",
            "Vitamin E",
            "Zinc Oxide",
            "Titanium Dioxide",
            "Licorice (Glycyrrhiza Glabra) Extract"
        ],
        "benefits": [
            "Prevents sunburn",
            "Keeps skin healthy & safe",
            "Reduces tanning & dark spots",
            "Protects from UV rays"
        ],
        "howToUse": [
            "Apply on clean, dry skin",
            "Use the right amount",
            "Apply 15–20 minutes before sun exposure",
            "Massage gently",
            "Reapply every 2–3 hours",
            "Use daily"
        ],
        "ingredients": "Water, EDTA 2Na, Glycerin, Stearic Acid, Microwax Ewax, Glyceryl Mono Stearate SE, Cetostearyl Alcohol, Ethylhexyl Methoxycinnamate, Butyl Methoxydibenzoylmethane, Benzophenone-3, Butylene Glycol, Phospholipid, Zinc Oxide, Titanium Dioxide, Isopropyl Myristate, Niacinamide, Caprylic/Capric Triglyceride, Dimethicone, Vitamin E Acetate, Glycyrrhiza Glabra (Licorice) Extract, Ethylhexylglycerin, Phenoxyethanol",
        "tags": ["Weightless Daily Protection", "Non-Greasy"],
        "images": [
            "/images/sunscreen.png",
            "/images/sunscreen_back.png",
            "/images/sunscreen_texture.png",
            "/images/sunscreen.png"
        ]
    },
    {
        "id": "face-wash",
        "slug": "face-wash",
        "name": "Bright Skin Face Wash",
        "category": "face-wash",
        "price": 395.0,
        "rating": 4.8,
        "netVolume": "100 mL",
        "subtitle": "Effective Gentle Care — Deep Cleansing Formula",
        "badge": "For All Skin Types",
        "themeColor": "brand-secondary",
        "keyActives": [
            "Salicylic Acid",
            "Niacinamide",
            "Alpha Arbutin",
            "Glycolic Acid"
        ],
        "benefits": [
            "For All Skin Types",
            "Fragrance Free",
            "Daily Use",
            "Deeply Cleanses & Brightens"
        ],
        "howToUse": [
            "Wet Face",
            "Massage Gently",
            "Rinse Well"
        ],
        "ingredients": "Water, Glycerin, Sodium Laureth Sulfate, Cocamidopropyl Betaine, Coco Diethanolamine, Coco Glucoside, Niacinamide, Alpha Arbutin, Glycyrrhiza Glabra (Licorice Extract), Carica Papaya (Papaya Extract), Salicylic Acid, Glycolic Acid, Aloe Barbadensis Extract, D-Panthenol, Allantoin, Disodium EDTA, PEG-150 Distearate, DMDM Hydantoin, Fragrance, Citric Acid",
        "caution": [
            "For external use only",
            "Avoid contact with eyes",
            "Discontinue use if irritation occurs",
            "Keep out of reach of children"
        ],
        "tags": ["For All Skin Types", "Fragrance Free", "Daily Use"],
        "images": [
            "/images/facewash.png",
            "/images/facewash_back.png",
            "/images/facewash_texture.png",
            "/images/facewash.png"
        ]
    },
    {
        "id": "combo",
        "slug": "combo",
        "name": "The Glow Duo (Combo)",
        "category": "combo",
        "price": 999.0,
        "rating": 3.5,
        "originalPrice": 1085.0,
        "savings": 86.0,
        "netVolume": "50 mL + 100 mL",
        "subtitle": "Complete Daily Ritual — Powerful Protection & Effective Gentle Care",
        "badge": "Best Value",
        "themeColor": "brand-dark",
        "keyActives": [
            "2% Niacinamide",
            "Salicylic Acid",
            "Alpha Arbutin",
            "Zinc Oxide",
            "Vitamin E",
            "Glycolic Acid"
        ],
        "benefits": [
            "Complete Daily skincare ritual",
            "Maximum protection & gentle wash",
            "Saves ₹86 over individual prices",
            "Dermatologist approved actives"
        ],
        "howToUse": [
            "Cleanse face thoroughly with Bright Skin Face Wash",
            "Pat dry and follow with skincare routine",
            "Apply Ultra Light Sunscreen SPF 50+ generously before going out"
        ],
        "ingredients": "Refer to individual product ingredient lists.",
        "tags": ["Bestseller", "Daily Routine Set", "Complete Care"],
        "images": [
            "/images/combo.png",
            "/images/sunscreen.png",
            "/images/facewash.png",
            "/images/combo.png"
        ]
    }
]

@app.on_event("startup")
async def startup_event():
    # Ensure collections and indexes exist
    try:
        await users_collection.create_index("email", unique=True)
        await orders_collection.create_index("order_number", unique=True)
        print("MongoDB users and orders collection indexes initialized.")
    except Exception as e:
        print("Index creation warning:", e)

    # Continue testimonial videos interrupted by a restart; keep a reference so the task isn't collected
    app.state.video_resume_task = asyncio.create_task(cloudinary_videos.resume_processing(testimonials_collection))

    # Seed products if empty
    count = await products_collection.count_documents({})
    if count == 0:
        await products_collection.insert_many(SEED_PRODUCTS)
        print("Database seeded with default products.")
    else:
        # Migrate existing products to set category field if missing
        await products_collection.update_many({"id": "sunscreen", "category": {"$exists": False}}, {"$set": {"category": "sunscreen"}})
        await products_collection.update_many({"id": "face-wash", "category": {"$exists": False}}, {"$set": {"category": "face-wash"}})
        await products_collection.update_many({"id": "combo", "category": {"$exists": False}}, {"$set": {"category": "combo"}})

    # Seed coupons if empty
    coupon_count = await coupons_collection.count_documents({})
    if coupon_count == 0:
        default_coupon = {
            "code": "GLOW10",
            "discount_type": "percent",
            "value": 10.0,
            "min_purchase": 0.0,
            "buy_qty": 0,
            "get_qty": 0,
            "target_product_id": None,
            "description": "10% off storewide!",
            "is_active": True
        }
        await coupons_collection.insert_one(default_coupon)
        print("Database seeded with default coupons.")

# --- Authentication Routes ---
@app.post("/api/auth/signup", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def signup(user_in: UserCreate):
    existing = await users_collection.find_one({"email": user_in.email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    hashed = get_password_hash(user_in.password)
    user_dict = {
        "email": user_in.email,
        "name": user_in.name,
        "password": hashed,
        "created_at": datetime.now(timezone.utc)
    }
    result = await users_collection.insert_one(user_dict)
    user_dict["_id"] = result.inserted_id
    return user_dict

@app.post("/api/auth/login", response_model=Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    user = await users_collection.find_one({"email": form_data.username})
    if not user or not verify_password(form_data.password, user["password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token = create_access_token(data={"sub": user["email"]})
    return {"access_token": access_token, "token_type": "bearer"}

# Extra login JSON route for easy call from fetch
@app.post("/api/auth/login-json", response_model=Token)
async def login_json(body: dict = Body(...)):
    email = body.get("email")
    password = body.get("password")
    if not email or not password:
        raise HTTPException(status_code=400, detail="Email and password required")
    
    user = await users_collection.find_one({"email": email})
    if not user or not verify_password(password, user["password"]):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
        
    access_token = create_access_token(data={"sub": user["email"]})
    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/api/auth/me", response_model=UserResponse)
async def get_me(current_user: dict = Depends(get_current_user)):
    return current_user

@app.post("/api/auth/forgot-password")
async def forgot_password(req: ForgotPasswordRequest):
    user = await users_collection.find_one({"email": req.email})
    if not user:
        raise HTTPException(status_code=404, detail="No account registered with this email address.")
    
    # Generate 6-digit OTP
    otp = str(random.randint(100000, 999999))
    from datetime import timedelta
    expiry = datetime.utcnow() + timedelta(minutes=15)
    
    await users_collection.update_one(
        {"email": req.email},
        {"$set": {"reset_otp": otp, "reset_otp_expiry": expiry}}
    )
    
    smtp_server = os.getenv("SMTP_HOST")
    smtp_port = os.getenv("SMTP_PORT", 587)
    smtp_user = os.getenv("SMTP_USER")
    smtp_pass = os.getenv("SMTP_PASS")
    sender_email = smtp_user
    
    if all([smtp_server, smtp_user, smtp_pass]):
        msg = EmailMessage()
        msg['Subject'] = "Luscent Glow - Password Reset OTP"
        msg['From'] = f"Luscent Glow <{sender_email}>"
        msg['To'] = req.email

        msg.set_content(f"Hello,\n\nYour OTP for password reset is: {otp}\n\nThis OTP is valid for 15 minutes.\n\nLuscent Glow Team")
        
        msg.add_alternative(f"""\
        <html>
          <body>
            <h2 style="color:#d97743;">Password Reset Request</h2>
            <p>Hello,</p>
            <p>We received a request to reset your password. Use the following OTP to proceed:</p>
            <h3 style="background:#f4f4f4; padding:10px; display:inline-block; letter-spacing:2px; border-radius:5px;">{otp}</h3>
            <p>This OTP is valid for 15 minutes.</p>
            <br/>
            <p>Luscent Glow Team</p>
          </body>
        </html>
        """, subtype='html')

        try:
            context = ssl.create_default_context()
            server = smtplib.SMTP(smtp_server, int(smtp_port))
            if int(smtp_port) == 587:
                server.starttls(context=context)
            server.login(smtp_user, smtp_pass)
            server.send_message(msg)
            server.quit()
            print(f"OTP email successfully sent to {req.email}")
        except Exception as e:
            print(f"Failed to send OTP email: {e}")
            
    return {
        "message": "Reset OTP sent to your email address."
    }

@app.post("/api/auth/reset-password")
async def reset_password(req: ResetPasswordRequest):
    user = await users_collection.find_one({"email": req.email})
    if not user:
        raise HTTPException(status_code=404, detail="User account not found.")
    
    saved_otp = user.get("reset_otp")
    expiry = user.get("reset_otp_expiry")
    
    if not saved_otp or saved_otp != req.otp:
        raise HTTPException(status_code=400, detail="Invalid verification OTP.")
    
    if not expiry or expiry < datetime.utcnow():
        raise HTTPException(status_code=400, detail="Verification OTP has expired. Please request a new one.")
    
    hashed_pwd = get_password_hash(req.new_password)
    await users_collection.update_one(
        {"email": req.email},
        {
            "$set": {"password": hashed_pwd},
            "$unset": {"reset_otp": "", "reset_otp_expiry": ""}
        }
    )
    
    return {"message": "Password reset successfully! You can now log in with your new password."}

@app.post("/api/auth/change-password")
async def change_password(req: ChangePasswordRequest, current_user: dict = Depends(get_current_user)):
    user = await users_collection.find_one({"email": current_user["email"]})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
        
    if not verify_password(req.current_password, user["password"]):
        raise HTTPException(status_code=400, detail="Incorrect current password")
        
    hashed_pwd = get_password_hash(req.new_password)
    await users_collection.update_one(
        {"email": user["email"]},
        {"$set": {"password": hashed_pwd}}
    )
    return {"message": "Password changed successfully"}


# --- Products Routes ---
@app.get("/api/products", response_model=List[ProductResponse])
async def get_products():
    cursor = products_collection.find({})
    products = []
    async for document in cursor:
        prod_id = document.get("id")
        if prod_id == "combo":
            fw_inv = await inventory_collection.find_one({"product_id": "face-wash"})
            ss_inv = await inventory_collection.find_one({"product_id": "sunscreen"})
            fw_avail = fw_inv["available"] if fw_inv else 0
            ss_avail = ss_inv["available"] if ss_inv else 0
            document["available_stock"] = min(fw_avail, ss_avail)
        else:
            inv = await inventory_collection.find_one({"product_id": prod_id})
            document["available_stock"] = inv["available"] if inv else 0
        products.append(document)
    return products

@app.get("/api/products/{slug_or_id}", response_model=ProductResponse)
async def get_product(slug_or_id: str):
    product = await products_collection.find_one({"$or": [{"id": slug_or_id}, {"slug": slug_or_id}]})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    prod_id = product.get("id")
    if prod_id == "combo":
        fw_inv = await inventory_collection.find_one({"product_id": "face-wash"})
        ss_inv = await inventory_collection.find_one({"product_id": "sunscreen"})
        fw_avail = fw_inv["available"] if fw_inv else 0
        ss_avail = ss_inv["available"] if ss_inv else 0
        product["available_stock"] = min(fw_avail, ss_avail)
    else:
        inv = await inventory_collection.find_one({"product_id": prod_id})
        product["available_stock"] = inv["available"] if inv else 0
    return product


# --- Order Emails ---
def get_site_url(request: Request) -> str:
    # SITE_URL wins if set; otherwise use the origin the request came from, so links follow whichever domain is live
    site_url = os.getenv("SITE_URL") or request.headers.get("origin") or str(request.base_url)
    return site_url.rstrip("/")

def send_order_email(order: dict, kind: str, site_url: str):
    """Send an order email to the customer. kind is "confirmed" (order placed) or "shipped" (AWB booked)."""
    to_email = order.get("email") or order.get("user_id")
    if not to_email or "@" not in to_email or to_email == "guest@luscentglow.com":
        print(f"No customer email on order {order.get('order_number')}, skipping {kind} email")
        return

    smtp_server = os.getenv("SMTP_HOST")
    smtp_port = int(os.getenv("SMTP_PORT", 587))
    smtp_user = os.getenv("SMTP_USER")
    smtp_pass = os.getenv("SMTP_PASS")
    if not all([smtp_server, smtp_user, smtp_pass]):
        print(f"Warning: SMTP credentials not set in .env. {kind} email for {order.get('order_number')} not sent.")
        return

    esc = html_lib.escape
    order_number = order.get("order_number", "")
    awb = order.get("tracking_number")
    track_url = f"{site_url}/track?id={quote(awb or order_number)}"
    # Mock AWBs (DLV...) don't exist on Delhivery, so only link real numeric waybills
    delhivery_url = f"https://www.delhivery.com/track/package/{awb}" if awb and awb.isdigit() else None
    name = order.get("name", "")
    total = float(order.get("totalPrice") or 0)
    payment = "Cash on Delivery" if order.get("paymentMethod") == "cod" else "Prepaid"
    address = ", ".join(str(order.get(k)) for k in ("address", "city", "state", "pincode") if order.get(k))

    if kind == "shipped":
        subject = f"Your Luscent Glow order {order_number} has shipped!"
        heading = "Your order is on its way!"
        intro = "Great news! Your order has been handed over to our delivery partner. You can follow your package using the link below."
    else:
        subject = f"Order Confirmed - {order_number} | Luscent Glow"
        heading = "Thank you for your order!"
        intro = "Your order has been confirmed and is being prepared. We'll email you again with the courier tracking number once it ships."

    item_rows = "".join(
        f"""<tr>
              <td style="padding:8px 0; border-bottom:1px solid #eeeeee;">{esc(str(it.get('name', '')))} &times; {int(it.get('quantity', 0))}</td>
              <td style="padding:8px 0; border-bottom:1px solid #eeeeee; text-align:right;">&#8377;{float(it.get('price', 0)) * int(it.get('quantity', 0)):.2f}</td>
            </tr>"""
        for it in order.get("items", [])
    )
    discount = float(order.get("discountAmount") or 0)
    discount_row = f"""<tr><td style="padding:8px 0; color:#2e7d32;">Discount</td><td style="padding:8px 0; text-align:right; color:#2e7d32;">-&#8377;{discount:.2f}</td></tr>""" if discount > 0 else ""

    def info_cell(label, value):
        return f"""<td style="vertical-align:top; padding:4px 8px;">
                    <div style="font-size:11px; color:#888888; text-transform:uppercase; letter-spacing:1px;">{label}</div>
                    <div style="font-size:16px; font-weight:bold; color:#0F0F0F; margin-top:4px;">{value}</div>
                  </td>"""

    info_cells = info_cell("Order Number", esc(order_number)) + info_cell("Payment", payment)
    tracking_row = ""
    if kind == "shipped" and awb:
        delhivery_link = f"""<div style="margin-top:4px;"><a href="{delhivery_url}" style="font-size:12px; color:#d97743;">Track on Delhivery</a></div>""" if delhivery_url else ""
        tracking_row = f"""<tr>
                  <td colspan="2" style="padding:12px 8px 4px 8px; border-top:1px solid #e4e4e4;">
                    <div style="font-size:11px; color:#888888; text-transform:uppercase; letter-spacing:1px;">Tracking Number ({esc(order.get('carrier') or 'Delhivery')})</div>
                    <div style="font-size:16px; font-weight:bold; color:#0F0F0F; margin-top:4px; letter-spacing:1px;">{esc(awb)}</div>{delhivery_link}
                  </td>
                </tr>"""

    msg = EmailMessage()
    msg['Subject'] = subject
    msg['From'] = f"Luscent Glow <{smtp_user}>"
    msg['To'] = to_email
    msg.set_content(
        f"Hi {name},\n\n{intro}\n\nOrder Number: {order_number}\n"
        + (f"Tracking Number (AWB): {awb}\n" if kind == "shipped" and awb else "")
        + f"Total: Rs. {total:.2f} ({payment})\n\nTrack your order: {track_url}\n\nLuscent Glow Team"
    )
    msg.add_alternative(f"""\
    <html>
      <body style="margin:0; padding:0; background-color:#f9f9f9; font-family:Arial, sans-serif; color:#333333;">
        <div style="max-width:600px; margin:20px auto; background:#ffffff; border-radius:8px; overflow:hidden; box-shadow:0 4px 6px rgba(0,0,0,0.05);">
          <div style="background-color:#0F0F0F; padding:24px; text-align:center;">
            <h1 style="color:#ffffff; margin:0; font-size:22px; letter-spacing:2px;">LUSCENT GLOW</h1>
          </div>
          <div style="padding:30px;">
            <h2 style="color:#d97743; margin-top:0;">{heading}</h2>
            <p>Hi {esc(name)},</p>
            <p style="line-height:1.6;">{intro}</p>
            <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:#f4f4f4; border-radius:6px; margin:20px 0; padding:12px 8px;">
              <tr>
                {info_cells}
              </tr>
              {tracking_row}
            </table>
            <table style="width:100%; border-collapse:collapse; font-size:14px;">
              {item_rows}
              {discount_row}
              <tr>
                <td style="padding:10px 0; font-weight:bold;">Total</td>
                <td style="padding:10px 0; font-weight:bold; text-align:right;">&#8377;{total:.2f}</td>
              </tr>
            </table>
            <p style="margin-top:20px; font-size:13px; color:#666666;"><strong>Shipping to:</strong> {esc(address)}</p>
            <div style="text-align:center; margin:30px 0 10px 0;">
              <a href="{track_url}" style="background-color:#d97743; color:#ffffff; text-decoration:none; padding:14px 28px; border-radius:6px; font-weight:bold; display:inline-block;">Track Your Order</a>
            </div>
          </div>
          <div style="background-color:#f4f4f4; padding:15px; text-align:center; font-size:12px; color:#888888;">
            <p style="margin:0;">Questions? Write to us at theluscentglow@gmail.com</p>
            <p style="margin:5px 0 0 0;">&copy; {datetime.now().year} Luscent Glow. All rights reserved.</p>
          </div>
        </div>
      </body>
    </html>
    """, subtype='html')

    try:
        context = ssl.create_default_context()
        server = smtplib.SMTP(smtp_server, smtp_port)
        if smtp_port == 587:
            server.starttls(context=context)
        server.login(smtp_user, smtp_pass)
        server.send_message(msg)
        server.quit()
        print(f"Order {kind} email sent to {to_email} for {order_number}")
    except Exception as e:
        print(f"Failed to send order {kind} email for {order_number}: {e}")

# --- Orders Routes ---
@app.post("/api/orders", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
async def create_order(order_in: OrderCreate, request: Request, background_tasks: BackgroundTasks, current_user: Optional[dict] = Depends(get_current_user_optional)):
    # Duplicate prevention (check if identical order was created within the last 5 seconds)
    from datetime import timedelta
    recent_cutoff = datetime.now(timezone.utc) - timedelta(seconds=5)
    dup_query = {
        "phone": order_in.phone,
        "totalPrice": order_in.totalPrice,
        "created_at": {"$gte": recent_cutoff}
    }
    if current_user:
        dup_query["user_id"] = current_user["email"]
        
    recent_duplicate = await orders_collection.find_one(dup_query)
    if recent_duplicate:
        return recent_duplicate

    # Calculate order number (or use provided order_number)
    order_number = order_in.order_number or f"LG-{random.randint(100000, 999999)}"
    
    order_dict = order_in.dict()
    order_dict["order_number"] = order_number
    order_dict["user_id"] = current_user["email"] if current_user else None
    order_dict["email"] = (order_dict.get("email") or "").strip() or (current_user["email"] if current_user else None)
    order_dict["status"] = "pending"
    order_dict["source"] = "offline" if order_dict.get("source") == "offline" else "online"
    if not order_dict.get("paymentStatus"):
        order_dict["paymentStatus"] = "unpaid" if order_dict.get("paymentMethod") == "cod" else "paid"
    order_dict["created_at"] = datetime.now(timezone.utc)
    
    # Inventory Validation Logic
    for item in order_in.items:
        products_to_check = [item.id]
        if item.id == "combo":
            products_to_check = ["face-wash", "sunscreen"]
            
        for pid in products_to_check:
            inv = await inventory_collection.find_one({"product_id": pid})
            available = inv["available"] if inv else 0
            if available < item.quantity:
                raise HTTPException(status_code=400, detail=f"Insufficient stock for product: {pid}")

    result = await orders_collection.insert_one(order_dict)
    order_dict["_id"] = result.inserted_id
    
    # Inventory Deduction Logic
    for item in order_in.items:
        products_to_update = [item.id]
        if item.id == "combo":
            products_to_update = ["face-wash", "sunscreen"]
            
        for pid in products_to_update:
            await inventory_collection.update_one(
                {"product_id": pid},
                {"$inc": {"available": -item.quantity, "reserved": item.quantity}},
                upsert=True
            )
            await inventory_history_collection.insert_one({
                "product_id": pid,
                "action": "order_placed",
                "pool": "reserved",
                "amount": item.quantity,
                "reason": f"Order {order_number}",
                "order_id": str(result.inserted_id),
                "created_at": datetime.now(timezone.utc)
            })
            
    background_tasks.add_task(send_order_email, dict(order_dict), "confirmed", get_site_url(request))
    return order_dict

@app.get("/api/orders", response_model=List[OrderResponse])
async def get_orders(current_user: dict = Depends(get_current_user)):
    cursor = orders_collection.find({"user_id": current_user["email"]}).sort("created_at", -1)
    orders = []
    async for document in cursor:
        orders.append(document)
    return orders


# --- Contact Routes ---
@app.post("/api/contact", response_model=ContactResponse, status_code=status.HTTP_201_CREATED)
async def create_contact(contact_in: ContactCreate):
    contact_dict = contact_in.dict()
    contact_dict["created_at"] = datetime.now(timezone.utc)
    result = await contacts_collection.insert_one(contact_dict)
    contact_dict["_id"] = result.inserted_id
    return contact_dict

@app.get("/api/contacts", response_model=List[ContactResponse])
async def get_all_contacts(current_user: dict = Depends(get_admin_user)):
    contacts_cursor = contacts_collection.find().sort("created_at", -1)
    contacts = []
    async for doc in contacts_cursor:
        contacts.append(doc)
    return contacts

@app.delete("/api/contacts/{contact_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_contact(contact_id: str, current_user: dict = Depends(get_admin_user)):
    from bson import ObjectId
    try:
        obj_id = ObjectId(contact_id)
    except:
        raise HTTPException(status_code=400, detail="Invalid contact ID")
    
    result = await contacts_collection.delete_one({"_id": obj_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Contact inquiry not found")
    return {"message": "Inquiry deleted successfully"}


# --- Admin Subscribers Routes ---
@app.get("/api/admin/subscribers", response_model=List[SubscriberResponse])
async def get_all_subscribers(current_user: dict = Depends(get_admin_user)):
    subscribers_cursor = subscribers_collection.find().sort("created_at", -1)
    subscribers = []
    async for doc in subscribers_cursor:
        subscribers.append(doc)
    return subscribers

@app.delete("/api/admin/subscribers/{subscriber_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_subscriber(subscriber_id: str, current_user: dict = Depends(get_admin_user)):
    from bson import ObjectId
    try:
        obj_id = ObjectId(subscriber_id)
    except:
        raise HTTPException(status_code=400, detail="Invalid subscriber ID")
    
    result = await subscribers_collection.delete_one({"_id": obj_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Subscriber not found")
    return {"message": "Subscriber removed successfully"}


# --- Cart Event Routes ---
@app.post("/api/cart-events", status_code=status.HTTP_201_CREATED)
async def create_cart_event(event_in: CartEventCreate, current_user: Optional[dict] = Depends(get_current_user_optional)):
    event_dict = event_in.dict()
    event_dict["user_name"] = (current_user.get("name") or "Anonymous") if current_user else "Anonymous"
    event_dict["user_email"] = current_user.get("email") if current_user else None
    event_dict["created_at"] = datetime.now(timezone.utc)
    await cart_events_collection.insert_one(event_dict)
    return {"message": "Cart event recorded"}

@app.get("/api/admin/cart-events", response_model=List[CartEventResponse])
async def get_all_cart_events(current_user: dict = Depends(get_admin_user)):
    events_cursor = cart_events_collection.find().sort("created_at", -1).limit(1000)
    events = []
    async for doc in events_cursor:
        events.append(doc)
    return events

@app.delete("/api/admin/cart-events/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_cart_event(event_id: str, current_user: dict = Depends(get_admin_user)):
    from bson import ObjectId
    try:
        obj_id = ObjectId(event_id)
    except:
        raise HTTPException(status_code=400, detail="Invalid cart event ID")

    result = await cart_events_collection.delete_one({"_id": obj_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Cart event not found")
    return {"message": "Cart event removed successfully"}


async def send_broadcast_emails(subject: str, message: str):
    smtp_server = os.getenv("SMTP_HOST")
    smtp_port = os.getenv("SMTP_PORT", 587)
    smtp_user = os.getenv("SMTP_USER")
    smtp_pass = os.getenv("SMTP_PASS")
    sender_email = smtp_user
    
    if not all([smtp_server, smtp_user, smtp_pass]):
        print("Warning: SMTP credentials not set in .env. Broadcast aborted.")
        return

    # Fetch all subscribers
    subscribers = []
    subscribers_cursor = subscribers_collection.find()
    async for doc in subscribers_cursor:
        subscribers.append(doc["email"])

    if not subscribers:
        print("No subscribers found for broadcast.")
        return

    print(f"Starting broadcast to {len(subscribers)} subscribers...")
    
    # Establish SMTP connection
    try:
        context = ssl.create_default_context()
        server = smtplib.SMTP(smtp_server, int(smtp_port))
        if int(smtp_port) == 587:
            server.starttls(context=context)
        server.login(smtp_user, smtp_pass)
        
        for email in subscribers:
            try:
                msg = EmailMessage()
                msg['Subject'] = subject
                msg['From'] = f"Luscent Glow <{sender_email}>"
                msg['To'] = email
                
                # Wrap text message in premium HTML template
                html_body = f"""\
                <html>
                  <body style="font-family: sans-serif; color: #333333; line-height: 1.6; margin: 0; padding: 0; background-color: #FAF8F5;">
                    <table width="100%" cellpadding="0" cellspacing="0" style="background-color: #FAF8F5; padding: 20px;">
                      <tr>
                        <td align="center">
                          <table width="600" cellpadding="0" cellspacing="0" style="background-color: #ffffff; border-radius: 16px; overflow: hidden; box-shadow: 0 4px 10px rgba(0,0,0,0.05); border: 1px solid #e5e5e5;">
                            <!-- Header -->
                            <tr>
                              <td style="background-color: #ffffff; padding: 30px 40px; border-bottom: 1px solid #f0f0f0; text-align: center;">
                                <h2 style="color: #d97743; margin: 0; font-family: Georgia, serif; font-size: 24px;">Luscent Glow</h2>
                              </td>
                            </tr>
                            <!-- Body -->
                            <tr>
                              <td style="padding: 40px; color: #333333;">
                                <div style="font-size: 15px; color: #333333; white-space: pre-wrap; line-height: 1.6;">{message}</div>
                              </td>
                            </tr>
                            <!-- Footer -->
                            <tr>
                              <td style="background-color: #fafafa; padding: 20px; text-align: center; border-top: 1px solid #f0f0f0;">
                                <p style="margin: 0; font-size: 12px; color: #888888;">&copy; 2026 Luscent Glow. All rights reserved.</p>
                                <p style="margin: 5px 0 0 0; font-size: 11px; color: #aaaaaa;">You received this email because you subscribed to the Luscent Glow newsletter.</p>
                              </td>
                            </tr>
                          </table>
                        </td>
                      </tr>
                    </table>
                  </body>
                </html>
                """
                
                msg.set_content(message)
                msg.add_alternative(html_body, subtype='html')
                
                server.send_message(msg)
                print(f"Broadcast email sent to {email}")
            except Exception as inner_e:
                print(f"Failed to send broadcast email to {email}: {inner_e}")
                
        server.quit()
        print("Broadcast completed successfully.")
    except Exception as e:
        print(f"Failed to run SMTP broadcast connection: {e}")


@app.post("/api/admin/subscribers/broadcast")
async def broadcast_subscribers(body: BroadcastRequest, background_tasks: BackgroundTasks, current_user: dict = Depends(get_admin_user)):
    background_tasks.add_task(send_broadcast_emails, body.subject, body.message)
    return {"message": "Email broadcast has been queued successfully."}


# --- Admin Routes ---
@app.get("/api/admin/stats")
async def get_admin_stats(current_user: dict = Depends(get_admin_user)):
    users_count = await users_collection.count_documents({"is_deleted": {"$ne": True}})
    deleted_users_count = await users_collection.count_documents({"is_deleted": True})
    products_count = await products_collection.count_documents({})
    orders_count = await orders_collection.count_documents({"is_deleted": {"$ne": True}})
    deleted_orders_count = await orders_collection.count_documents({"is_deleted": True})
    
    # Calculate revenue
    pipeline = [
        {"$match": {"is_deleted": {"$ne": True}}},
        {"$group": {"_id": None, "total": {"$sum": "$totalPrice"}}}
    ]
    cursor = orders_collection.aggregate(pipeline)
    total_revenue = 0
    async for result in cursor:
        total_revenue = result.get("total", 0)
        
    return {
        "users": users_count,
        "deleted_users": deleted_users_count,
        "products": products_count,
        "orders": orders_count,
        "deleted_orders": deleted_orders_count,
        "revenue": round(float(total_revenue or 0), 2)
    }

@app.get("/api/admin/users", response_model=List[UserResponse])
async def get_admin_users(current_user: dict = Depends(get_admin_user)):
    cursor = users_collection.find({})
    users = []
    async for document in cursor:
        users.append(document)
    return users

@app.put("/api/admin/users/{user_id}/soft-delete")
async def soft_delete_admin_user(user_id: str, current_user: dict = Depends(get_admin_user)):
    from bson import ObjectId
    result = await users_collection.update_one({"_id": ObjectId(user_id)}, {"$set": {"is_deleted": True}})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    return {"message": "User soft deleted successfully"}

@app.put("/api/admin/users/{user_id}/restore")
async def restore_admin_user(user_id: str, current_user: dict = Depends(get_admin_user)):
    from bson import ObjectId
    result = await users_collection.update_one({"_id": ObjectId(user_id)}, {"$set": {"is_deleted": False}})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    return {"message": "User restored successfully"}

@app.delete("/api/admin/users/{user_id}")
async def hard_delete_admin_user(user_id: str, current_user: dict = Depends(get_admin_user)):
    from bson import ObjectId
    result = await users_collection.delete_one({"_id": ObjectId(user_id)})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    return {"message": "User permanently deleted"}

@app.get("/api/admin/orders", response_model=List[OrderResponse])
async def get_admin_orders(current_user: dict = Depends(get_admin_user)):
    cursor = orders_collection.find({}).sort("created_at", -1)
    orders = []
    async for document in cursor:
        orders.append(document)
    return orders

async def cancel_delhivery_shipment_in_carrier(order: dict):
    awb = order.get("tracking_number")
    if not awb:
        return
        
    db_settings = await settings_collection.find_one({})
    delhivery_token = db_settings.get("delhivery_api_token") if db_settings else None
    
    if not delhivery_token or delhivery_token == "mock_token":
        print(f"Mock Delhivery Shipment Cancellation for AWB: {awb}")
        return
        
    delhivery_env = db_settings.get("delhivery_env", "sandbox")
    url = "https://track.delhivery.com/api/p/edit" if delhivery_env == "production" else "https://staging-express.delhivery.com/api/p/edit"
    
    payload = {
        "waybill": awb,
        "cancellation": True
    }
    
    try:
        async with httpx.AsyncClient() as client:
            res = await client.post(url, headers={"Authorization": f"Token {delhivery_token}", "Content-Type": "application/json"}, json=payload)
            if res.status_code != 200:
                print(f"Delhivery auto-cancellation API returned error: {res.text}")
    except Exception as e:
        print(f"Failed to connect to Delhivery API for auto-cancellation: {str(e)}")

async def cancel_order_in_db(order: dict):
    order_id = str(order["_id"])
    prev_status = order.get("status", "pending")
    
    # 1. Update order in database
    await orders_collection.update_one(
        {"_id": order["_id"]},
        {"$set": {"is_deleted": True, "status": "cancelled"}}
    )
    
    # 2. If prev_status was pending, restore inventory
    if prev_status == "pending":
        items = order.get("items", [])
        for item in items:
            products_to_update = [item.get("id")]
            if item.get("id") == "combo":
                products_to_update.extend(["face-wash", "sunscreen"])
            
            for pid in products_to_update:
                await inventory_collection.update_one(
                    {"product_id": pid},
                    {"$inc": {"reserved": -item.get("quantity", 0), "available": item.get("quantity", 0)}}
                )
                await inventory_history_collection.insert_one({
                    "product_id": pid,
                    "action": "cancelled_webhook",
                    "pool": "available",
                    "amount": item.get("quantity", 0),
                    "reason": f"Delhivery Webhook Order {order.get('order_number')}",
                    "order_id": order_id,
                    "created_at": datetime.now(timezone.utc)
                })

@app.put("/api/admin/orders/{order_id}/soft-delete")
async def soft_delete_admin_order(order_id: str, current_user: dict = Depends(get_admin_user)):
    from bson import ObjectId
    order = None
    try:
        order = await orders_collection.find_one({"_id": ObjectId(order_id)})
    except Exception:
        pass
    if not order:
        order = await orders_collection.find_one({"_id": order_id})
    if not order:
        order = await orders_collection.find_one({"id": order_id})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
        
    if order.get("tracking_number"):
        await cancel_delhivery_shipment_in_carrier(order)
        
    await cancel_order_in_db(order)
    return {"message": "Order soft deleted successfully"}

@app.put("/api/admin/orders/{order_id}/restore")
async def restore_admin_order(order_id: str, current_user: dict = Depends(get_admin_user)):
    from bson import ObjectId
    result = await orders_collection.update_one({"_id": ObjectId(order_id)}, {"$set": {"is_deleted": False}})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Order not found")
    return {"message": "Order restored successfully"}

@app.delete("/api/admin/orders/{order_id}")
async def hard_delete_admin_order(order_id: str, current_user: dict = Depends(get_admin_user)):
    from bson import ObjectId
    order = await orders_collection.find_one({"_id": ObjectId(order_id)})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
        
    if order.get("tracking_number"):
        await cancel_delhivery_shipment_in_carrier(order)
        
    prev_status = order.get("status", "pending")
    if prev_status == "pending":
        items = order.get("items", [])
        for item in items:
            products_to_update = [item.get("id")]
            if item.get("id") == "combo":
                products_to_update.extend(["face-wash", "sunscreen"])
            
            for pid in products_to_update:
                await inventory_collection.update_one(
                    {"product_id": pid},
                    {"$inc": {"reserved": -item.get("quantity", 0), "available": item.get("quantity", 0)}}
                )
                await inventory_history_collection.insert_one({
                    "product_id": pid,
                    "action": "hard_deleted",
                    "pool": "available",
                    "amount": item.get("quantity", 0),
                    "reason": f"Hard Deleted Order {order.get('order_number')}",
                    "order_id": order_id,
                    "created_at": datetime.now(timezone.utc)
                })
                
    result = await orders_collection.delete_one({"_id": ObjectId(order_id)})
    return {"message": "Order permanently deleted"}

@app.put("/api/admin/orders/{order_id}/status")
async def update_order_status(order_id: str, body: OrderStatusUpdate, request: Request, background_tasks: BackgroundTasks, current_user: dict = Depends(get_admin_user)):
    from bson import ObjectId
    status_val = body.status
    if not status_val:
        raise HTTPException(status_code=400, detail="Status value required")
    
    # Check if order exists first
    order = await orders_collection.find_one({"_id": ObjectId(order_id)})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
        
    if status_val == "cancelled":
        if order.get("tracking_number"):
            await cancel_delhivery_shipment_in_carrier(order)
        
    # If shipping, trigger Delhivery shipment booking
    if status_val == "shipped":
        if order:
            db_settings = await settings_collection.find_one({})
            delhivery_token = db_settings.get("delhivery_api_token") if db_settings else None
            delhivery_env = db_settings.get("delhivery_env", "sandbox") if db_settings else "sandbox"
            delhivery_warehouse = db_settings.get("delhivery_warehouse", "Luscentglow Warehouse") if db_settings else "Luscentglow Warehouse"
            
            awb = None
            if delhivery_token and delhivery_token != "mock_token":
                delhivery_url = (
                    "https://track.delhivery.com/api/cmu/create.json" 
                    if delhivery_env == "production" 
                    else "https://staging-express.delhivery.com/api/cmu/create.json"
                )
                
                shipment_data = {
                    "shipments": [
                        {
                            "name": order.get("name"),
                            "add": order.get("address"),
                            "phone": (lambda p: p if len(p) >= 10 else "9999999999")("".join(filter(str.isdigit, str(order.get("phone", ""))))),
                            "pin": (lambda p: p if len(p) == 6 else "400001")("".join(filter(str.isdigit, str(order.get("pincode", ""))))),
                            "payment_mode": "COD" if order.get("paymentMethod") == "cod" else "Prepaid",
                            "order": f"{order.get('order_number')}-{int(__import__('time').time())}",
                            "amount": order.get("totalPrice"),
                            "cod_amount": order.get("totalPrice") if order.get("paymentMethod") == "cod" else 0
                        }
                    ],
                    "pickup_location": {
                        "name": delhivery_warehouse
                    }
                }
                
                try:
                    import json
                    async with httpx.AsyncClient() as client:
                        response = await client.post(
                            delhivery_url,
                            headers={"Authorization": f"Token {delhivery_token}"},
                            data={"format": "json", "data": json.dumps(shipment_data)}
                        )
                        if response.status_code == 200:
                            res_json = response.json()
                            
                            # Delhivery API might return 200 OK but with an error flag inside the JSON
                            if not res_json.get("success", True) or "error" in res_json:
                                error_msg = res_json.get("error")
                                if not error_msg:
                                    import json as json_lib
                                    error_msg = json_lib.dumps(res_json)
                                raise HTTPException(status_code=400, detail=f"Delhivery Booking Failed: {error_msg}")
                                
                            packages = res_json.get("packages", [])
                            if packages:
                                # Sometimes package status might indicate error
                                if packages[0].get("status") == "Fail":
                                    err_msg = packages[0].get("remarks", ["Unknown error"])[0]
                                    raise HTTPException(status_code=400, detail=f"Delhivery Booking Failed: {err_msg}")
                                    
                                awb = packages[0].get("waybill")
                        else:
                            # HTTP error from Delhivery
                            err_text = response.text
                            raise HTTPException(status_code=400, detail=f"Delhivery API Error ({response.status_code}): {err_text}")
                            
                except HTTPException:
                    raise  # Re-raise HTTP exceptions to bubble up to the client
                except Exception as e:
                    print("Delhivery Booking Error:", str(e))
                    raise HTTPException(status_code=500, detail=f"Failed to connect to Delhivery API: {str(e)}")
            
            # Fallback AWB if mock token
            if not awb:
                awb = "DLV" + "".join([str(random.randint(0, 9)) for _ in range(10)])
                
            await orders_collection.update_one(
                {"_id": ObjectId(order_id)},
                {"$set": {"tracking_number": awb, "carrier": "Delhivery", "delhivery_status": "Manifested"}}
            )
            if order.get("status") != "shipped":
                background_tasks.add_task(send_order_email, {**order, "tracking_number": awb, "carrier": "Delhivery"}, "shipped", get_site_url(request))
            
    # Finally, update the status in DB now that shipping hasn't thrown an error
    await orders_collection.update_one(
        {"_id": ObjectId(order_id)},
        {"$set": {"status": status_val}}
    )
    
    # Inventory updates based on status change
    prev_status = order.get("status", "pending")
    if status_val != prev_status:
        items = order.get("items", [])
        for item in items:
            products_to_update = [item.get("id")]
            if item.get("id") == "combo":
                products_to_update.extend(["face-wash", "sunscreen"])
            
            for pid in products_to_update:
                if status_val == "shipped" and prev_status == "pending":
                    # Deduct from reserved as it has left the warehouse
                    await inventory_collection.update_one({"product_id": pid}, {"$inc": {"reserved": -item.get("quantity", 0)}})
                    await inventory_history_collection.insert_one({"product_id": pid, "action": "shipped", "pool": "reserved", "amount": -item.get("quantity", 0), "reason": f"Order {order.get('order_number')}", "order_id": order_id, "created_at": datetime.now(timezone.utc)})
                
                elif status_val == "cancelled" and prev_status == "pending":
                    # Restore from reserved to available
                    await inventory_collection.update_one({"product_id": pid}, {"$inc": {"reserved": -item.get("quantity", 0), "available": item.get("quantity", 0)}})
                    await inventory_history_collection.insert_one({"product_id": pid, "action": "cancelled", "pool": "available", "amount": item.get("quantity", 0), "reason": f"Order {order.get('order_number')}", "order_id": order_id, "created_at": datetime.now(timezone.utc)})
                

            
    return {"message": "Status updated successfully"}

@app.post("/api/admin/products")
async def create_admin_product(body: ProductCreate, current_user: dict = Depends(get_admin_user)):
    product_id = body.id
    if not product_id:
        raise HTTPException(status_code=400, detail="Product ID required")
        
    # Check if exists
    exists = await products_collection.find_one({"id": product_id})
    if exists:
        raise HTTPException(status_code=400, detail="Product ID already exists")
        
    await products_collection.insert_one(body.dict())
    return {"message": "Product created successfully"}

@app.put("/api/admin/products/{product_id}")
async def update_admin_product(product_id: str, body: ProductUpdate, current_user: dict = Depends(get_admin_user)):
    body_dict = body.dict(exclude_unset=True)
    body_dict.pop("_id", None)
    result = await products_collection.update_one(
        {"id": product_id},
        {"$set": body_dict}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Product not found")
    return {"message": "Product updated successfully"}

@app.delete("/api/admin/products/{product_id}")
async def delete_admin_product(product_id: str, current_user: dict = Depends(get_admin_user)):
    result = await products_collection.delete_one({"id": product_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Product not found")
    return {"message": "Product deleted successfully"}

@app.post("/api/admin/login")
async def admin_login(body: dict = Body(...)):
    username = body.get("username")
    password = body.get("password")
    
    expected_user = os.getenv("ADMIN_USERNAME", "admin")
    expected_pass = os.getenv("ADMIN_PASSWORD", "adminsecret")
    
    if username == expected_user and password == expected_pass:
        token = create_access_token(data={"sub": username, "role": "admin"})
        return {"success": True, "token": token}
    else:
        raise HTTPException(status_code=401, detail="Invalid admin credentials")

# --- Coupon Routes ---
@app.get("/api/admin/coupons", response_model=List[CouponResponse])
async def list_admin_coupons(current_user: dict = Depends(get_admin_user)):
    cursor = coupons_collection.find({})
    results = []
    async for doc in cursor:
        results.append(doc)
    return results

@app.post("/api/admin/coupons")
async def create_admin_coupon(body: CouponBase, current_user: dict = Depends(get_admin_user)):
    code_upper = body.code.upper()
    exists = await coupons_collection.find_one({"code": code_upper})
    if exists:
        raise HTTPException(status_code=400, detail="Coupon code already exists")
    
    coupon_dict = body.dict()
    coupon_dict["code"] = code_upper
    await coupons_collection.insert_one(coupon_dict)
    return {"message": "Coupon created successfully"}

@app.put("/api/admin/coupons/{code}")
async def update_admin_coupon(code: str, body: CouponBase, current_user: dict = Depends(get_admin_user)):
    code_upper = code.upper()
    new_code_upper = body.code.strip().upper()
    if new_code_upper != code_upper:
        duplicate = await coupons_collection.find_one({"code": new_code_upper})
        if duplicate:
            raise HTTPException(status_code=400, detail="Coupon code already exists")

    body_dict = body.dict()
    body_dict.pop("_id", None)
    body_dict["code"] = new_code_upper
    
    result = await coupons_collection.update_one(
        {"code": code_upper},
        {"$set": body_dict}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Coupon not found")
    return {"message": "Coupon updated successfully"}

@app.delete("/api/admin/coupons/{code}")
async def delete_admin_coupon(code: str, current_user: dict = Depends(get_admin_user)):
    code_upper = code.upper()
    result = await coupons_collection.delete_one({"code": code_upper})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Coupon not found")
    return {"message": "Coupon deleted successfully"}

@app.get("/api/coupons", response_model=List[CouponResponse])
async def list_public_coupons():
    cursor = coupons_collection.find({"is_active": True})
    results = []
    async for doc in cursor:
        results.append(doc)
    return results

@app.get("/api/coupons/{code}", response_model=CouponResponse)
async def validate_coupon(code: str):
    code_upper = code.upper()
    coupon = await coupons_collection.find_one({"code": code_upper})
    if not coupon:
        raise HTTPException(status_code=404, detail="Invalid coupon code")
    if not coupon.get("is_active", True):
        raise HTTPException(status_code=400, detail="Coupon is expired or inactive")
    return coupon

# --- Content Blocks CMS Routes (Public) ---
@app.get("/api/content")
async def get_all_content():
    """Returns all content blocks for frontend rendering."""
    blocks = await content_collection.find({}).to_list(100)
    result = {}
    for block in blocks:
        result[block["section_key"]] = block["content"]
    return result

@app.get("/api/content/{section_key}")
async def get_content_block(section_key: str):
    """Returns a single content block by section key."""
    block = await content_collection.find_one({"section_key": section_key})
    if not block:
        return {"section_key": section_key, "content": None}
    return {"section_key": block["section_key"], "content": block["content"]}

# --- Content Blocks CMS Routes (Admin) ---
@app.get("/api/admin/content")
async def get_admin_content(current_user: dict = Depends(get_admin_user)):
    """Returns all content blocks with IDs for admin management."""
    blocks = await content_collection.find({}).to_list(100)
    for b in blocks:
        b["_id"] = str(b["_id"])
    return blocks

@app.put("/api/admin/content/{section_key}")
async def upsert_content_block(section_key: str, body: dict = Body(...), current_user: dict = Depends(get_admin_user)):
    """Create or update a content block."""
    content = body.get("content")
    if content is None:
        raise HTTPException(status_code=400, detail="Missing 'content' field")
    from pymongo.errors import DocumentTooLarge
    try:
        result = await content_collection.update_one(
            {"section_key": section_key},
            {"$set": {"section_key": section_key, "content": content}},
            upsert=True
        )
    except DocumentTooLarge:
        raise HTTPException(status_code=413, detail="The uploaded images are too large. Please compress them to be under 10MB in total before saving.")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
        
    return {"message": f"Content block '{section_key}' saved successfully"}

import shutil

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "frontend", "public", "images", "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

@app.post("/api/admin/upload")
async def upload_image(file: UploadFile = File(...), replace_path: Optional[str] = Form(None), current_user: dict = Depends(get_admin_user)):
    if replace_path and replace_path.startswith("/images/"):
        file_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "frontend", "public", replace_path.lstrip("/"))
        url = replace_path
    else:
        file_path = os.path.join(UPLOAD_DIR, file.filename)
        url = f"/images/uploads/{file.filename}"
        
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    return {"url": url}
@app.delete("/api/admin/content/{section_key}")
async def delete_content_block(section_key: str, current_user: dict = Depends(get_admin_user)):
    """Delete a content block."""
    result = await content_collection.delete_one({"section_key": section_key})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail=f"Content block '{section_key}' not found")
    return {"message": f"Content block '{section_key}' deleted"}

# --- Integrations Settings Routes ---
@app.get("/api/admin/settings", response_model=SettingsResponse)
async def get_admin_settings(current_user: dict = Depends(get_admin_user)):
    settings = await settings_collection.find_one({})
    if not settings:
        return {
            "cashfree_app_id": "",
            "cashfree_secret_key": "",
            "cashfree_env": "sandbox",
            "razorpay_key_id": "",
            "razorpay_key_secret": "",
            "razorpay_env": "sandbox",
            "active_gateway": "cashfree",
            "delhivery_api_token": "",
            "delhivery_env": "sandbox",
            "delhivery_warehouse": "Luscentglow Warehouse",
            "social_instagram": "",
            "social_facebook": "",
            "social_twitter": "",
            "social_youtube": "",
            "online_payment_enabled": True
        }
    # Ensure default is returned if not in DB
    if "online_payment_enabled" not in settings:
        settings["online_payment_enabled"] = True
    if "active_gateway" not in settings:
        settings["active_gateway"] = "cashfree"
    if "razorpay_key_id" not in settings:
        settings["razorpay_key_id"] = ""
    if "razorpay_key_secret" not in settings:
        settings["razorpay_key_secret"] = ""
    if "razorpay_env" not in settings:
        settings["razorpay_env"] = "sandbox"
    return settings

@app.get("/api/settings/public")
async def get_public_settings():
    settings = await settings_collection.find_one({})
    if not settings:
        return {
            "social_instagram": "",
            "social_facebook": "",
            "social_twitter": "",
            "social_youtube": "",
            "online_payment_enabled": True,
            "active_gateway": "cashfree"
        }
    return {
        "social_instagram": settings.get("social_instagram", ""),
        "social_facebook": settings.get("social_facebook", ""),
        "social_twitter": settings.get("social_twitter", ""),
        "social_youtube": settings.get("social_youtube", ""),
        "online_payment_enabled": settings.get("online_payment_enabled", True),
        "active_gateway": settings.get("active_gateway", "cashfree")
    }

@app.post("/api/admin/settings")
async def save_admin_settings(body: SettingsBase, current_user: dict = Depends(get_admin_user)):
    await settings_collection.delete_many({}) # Keep only 1 active settings record
    await settings_collection.insert_one(body.dict())
    return {"message": "Settings saved successfully"}

# --- Cashfree PG Session Route ---
@app.post("/api/orders/cashfree-session")
async def create_cashfree_session(body: dict = Body(...)):
    # Load settings
    db_settings = await settings_collection.find_one({})
    if db_settings and not db_settings.get("online_payment_enabled", True):
        raise HTTPException(status_code=400, detail="Online payment gateway is currently disabled.")

    order_amount = body.get("amount")
    customer_name = body.get("name")
    customer_phone = body.get("phone")
    customer_email = body.get("email")
    order_id = body.get("order_id", "LG-" + str(random.randint(100000, 999999)))
    
    # Sanitize phone number to meet Cashfree's strict 10-digit requirements
    clean_phone = "".join([char for char in str(customer_phone) if char.isdigit()])
    if len(clean_phone) != 10:
        clean_phone = "9999999999"
    
    cf_app_id = db_settings.get("cashfree_app_id") if db_settings else None
    cf_secret = db_settings.get("cashfree_secret_key") if db_settings else None
    cf_env = db_settings.get("cashfree_env", "sandbox") if db_settings else "sandbox"
    
    # Fallback to Sandbox default mock keys if not configured in Settings
    if not cf_app_id or not cf_secret:
        cf_app_id = "TEST10313028cf5cf01309f4b3ab5b82031301"
        cf_secret = "cfsk_ma_sbox_4771744cb44274c5d4efd559812b1d03_9da30514"
        cf_env = "sandbox"
        
    cf_url = (
        "https://api.cashfree.com/pg/orders"
        if cf_env == "production"
        else "https://sandbox.cashfree.com/pg/orders"
    )
    
    headers = {
        "x-client-id": cf_app_id,
        "x-client-secret": cf_secret,
        "x-api-version": "2023-08-01",
        "Content-Type": "application/json"
    }
    
    return_url = body.get("return_url", os.getenv("FRONTEND_URL", f"http://localhost:{os.getenv('FRONTEND_PORT', '5173')}") + "/checkout")
    
    payload = {
        "order_amount": float(order_amount),
        "order_currency": "INR",
        "order_id": order_id,
        "customer_details": {
            "customer_id": "cust_" + clean_phone,
            "customer_phone": clean_phone,
            "customer_email": customer_email or "guest@luscentglow.com",
            "customer_name": customer_name
        },
        "order_meta": {
            "return_url": return_url
        }
    }
    
    try:
        async with httpx.AsyncClient() as client:
            res = await client.post(cf_url, json=payload, headers=headers)
            if res.status_code == 200:
                res_data = res.json()
                return {
                    "payment_session_id": res_data.get("payment_session_id"),
                    "order_id": order_id,
                    "cf_order_id": res_data.get("cf_order_id"),
                    "mode": cf_env
                }
            else:
                raise HTTPException(status_code=res.status_code, detail=f"Cashfree API Error: {res.text}")
    except HTTPException as he:
        raise he
    except Exception as e:
        # Fallback Mock Session if call fails or sandbox API down
        return {
            "payment_session_id": "mock_session_id_" + "".join([str(random.randint(0, 9)) for _ in range(8)]),
            "order_id": order_id,
            "cf_order_id": "mock_cf_" + order_id,
            "mode": cf_env,
            "is_mock": True
        }

# --- Razorpay PG Session Route ---
@app.post("/api/orders/razorpay-session")
async def create_razorpay_session(body: dict = Body(...)):
    # Load settings
    db_settings = await settings_collection.find_one({})
    if db_settings and not db_settings.get("online_payment_enabled", True):
        raise HTTPException(status_code=400, detail="Online payment gateway is currently disabled.")

    order_amount = body.get("amount")
    order_id = body.get("order_id", "LG-" + str(random.randint(100000, 999999)))

    rp_key = db_settings.get("razorpay_key_id") if db_settings else None
    rp_secret = db_settings.get("razorpay_key_secret") if db_settings else None
    rp_env = db_settings.get("razorpay_env", "sandbox") if db_settings else "sandbox"

    # Fallback to Sandbox default mock keys if not configured in Settings
    if not rp_key or not rp_secret:
        rp_key = "rzp_test_mockkeyid123"
        rp_secret = "mocksecretkey123"
        rp_env = "sandbox"

    # Razorpay amount is in paise (1 INR = 100 Paise)
    amount_paise = int(float(order_amount) * 100)

    url = "https://api.razorpay.com/v1/orders"
    payload = {
        "amount": amount_paise,
        "currency": "INR",
        "receipt": order_id
    }

    try:
        # If we have mock keys and we are in sandbox/mock mode, we can return a mock Razorpay order ID immediately
        if rp_key == "rzp_test_mockkeyid123":
            return {
                "id": "order_mock_" + "".join([str(random.randint(0, 9)) for _ in range(14)]),
                "amount": order_amount,
                "currency": "INR",
                "key_id": rp_key,
                "mode": rp_env,
                "is_mock": True
            }

        async with httpx.AsyncClient() as client:
            res = await client.post(url, json=payload, auth=(rp_key, rp_secret))
            if res.status_code == 200:
                res_data = res.json()
                return {
                    "id": res_data.get("id"),
                    "amount": order_amount,
                    "currency": "INR",
                    "key_id": rp_key,
                    "mode": rp_env
                }
            else:
                raise HTTPException(status_code=res.status_code, detail=f"Razorpay API Error: {res.text}")
    except HTTPException as he:
        raise he
    except Exception as e:
        # Fallback Mock Session if call fails or sandbox API down
        return {
            "id": "order_mock_" + "".join([str(random.randint(0, 9)) for _ in range(14)]),
            "amount": order_amount,
            "currency": "INR",
            "key_id": rp_key,
            "mode": rp_env,
            "is_mock": True
        }

@app.get("/api/orders/track/{identifier}")
async def track_order_public(identifier: str):
    # Try searching by order_number
    order = await orders_collection.find_one({"order_number": identifier})
    if not order:
        # Try searching by tracking_number
        order = await orders_collection.find_one({"tracking_number": identifier})
        
    if not order:
        raise HTTPException(status_code=404, detail="Order or tracking number not found")
        
    return {
        "order_number": order.get("order_number"),
        "status": order.get("status", "pending"),
        "carrier": order.get("carrier"),
        "tracking_number": order.get("tracking_number"),
        "created_at": order.get("created_at"),
        "items": [
            {
                "name": item.get("name"),
                "quantity": item.get("quantity")
            } for item in order.get("items", [])
        ]
    }

# --- Delhivery Fulfillment APIs ---
async def mark_pickup_scheduled(order_id: str, pickup_id: Optional[str]):
    await orders_collection.update_one(
        {"_id": ObjectId(order_id)},
        {"$set": {"pickup_scheduled": True, "pickup_id": pickup_id, "pickup_scheduled_at": datetime.now(timezone.utc)}}
    )

@app.post("/api/admin/orders/{order_id}/pickup")
async def schedule_delhivery_pickup(order_id: str):
    order = await orders_collection.find_one({"_id": ObjectId(order_id)})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
        
    db_settings = await settings_collection.find_one({})
    delhivery_token = db_settings.get("delhivery_api_token") if db_settings else None
    
    if not delhivery_token or delhivery_token == "mock_token":
        # Simulate success
        await mark_pickup_scheduled(order_id, "MOCK_PICKUP_123")
        return {"message": "Pickup scheduled successfully (mock)", "pickup_id": "MOCK_PICKUP_123"}
        
    delhivery_env = db_settings.get("delhivery_env", "sandbox")
    base = "https://track.delhivery.com" if delhivery_env == "production" else "https://staging-express.delhivery.com"
    url = f"{base}/fm/request/new/"

    # Pickup slot in IST: today 14:00 if requested before 13:00, otherwise the next day 11:00 (Delhivery doesn't pick up on Sundays)
    from datetime import timedelta
    now_ist = datetime.now(timezone(timedelta(hours=5, minutes=30)))
    if now_ist.hour < 13:
        pickup_day, pickup_time = now_ist, "14:00:00"
    else:
        pickup_day, pickup_time = now_ist + timedelta(days=1), "11:00:00"
    if pickup_day.weekday() == 6:
        pickup_day += timedelta(days=1)
        pickup_time = "11:00:00"

    payload = {
        "pickup_time": pickup_time,
        "pickup_date": pickup_day.strftime("%Y-%m-%d"),
        "pickup_location": db_settings.get("delhivery_warehouse", "Luscentglow Warehouse"),
        "expected_package_count": 1
    }

    try:
        async with httpx.AsyncClient(timeout=20) as client:
            res = await client.post(
                url,
                headers={"Authorization": f"Token {delhivery_token}", "Content-Type": "application/json", "Accept": "application/json"},
                json=payload,
            )
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Failed to connect to Delhivery: {str(e)}")

    try:
        res_json = res.json()
    except Exception:
        res_json = None

    if res.status_code in (200, 201) and isinstance(res_json, dict) and not res_json.get("error"):
        pickup_id = res_json.get("pickup_id") or res_json.get("pickupId")
        await mark_pickup_scheduled(order_id, str(pickup_id) if pickup_id else None)
        return {"message": "Pickup scheduled successfully", "response": res_json}

    # A pickup for this warehouse and date already exists — this package is covered by it
    if "already" in res.text.lower() or (isinstance(res_json, dict) and res_json.get("pr_exist")):
        await mark_pickup_scheduled(order_id, None)
        return {"message": "Pickup already scheduled for this date", "response": res_json}

    if isinstance(res_json, dict):
        err = res_json.get("error") or res_json.get("message") or res_json
        # Delhivery nests reasons under keys like {"prepaid": "Client wallet balance is ..."}
        detail = (err.get("message") or "; ".join(str(v) for v in err.values())) if isinstance(err, dict) else str(err)
    else:
        detail = f"Delhivery returned HTTP {res.status_code}. Check the API token, environment (sandbox/production) and warehouse name in Settings."
    print(f"Delhivery pickup error ({res.status_code}): {res.text[:500]}")
    raise HTTPException(status_code=400, detail=f"Delhivery pickup failed: {detail}")

@app.get("/api/admin/orders/{order_id}/label")
async def get_delhivery_label(order_id: str):
    order = await orders_collection.find_one({"_id": ObjectId(order_id)})
    if not order or not order.get("tracking_number"):
        raise HTTPException(status_code=404, detail="Tracking number not found")
        
    db_settings = await settings_collection.find_one({})
    delhivery_token = db_settings.get("delhivery_api_token") if db_settings else None
    awb = order.get("tracking_number")
    
    if not delhivery_token or delhivery_token == "mock_token":
        return {"url": f"https://mock-delhivery.com/label/{awb}.pdf"}
        
    delhivery_env = db_settings.get("delhivery_env", "sandbox")
    errors = []

    # Try fetching the PDF label URL (GET v2)
    label_url = f"https://track.delhivery.com/v2/get-label-urls/a4/{awb}" if delhivery_env == "production" else f"https://staging-express.delhivery.com/v2/get-label-urls/a4/{awb}"
    try:
        async with httpx.AsyncClient() as client:
            res_pdf = await client.get(label_url, headers={"Authorization": f"Token {delhivery_token}"})
            if res_pdf.status_code == 200:
                pdf_data = res_pdf.json()
                if "data" in pdf_data and "labels" in pdf_data["data"] and len(pdf_data["data"]["labels"]) > 0:
                    label_link = pdf_data["data"]["labels"][0].get("url")
                    if label_link: return {"url": label_link}
                if "label_url" in pdf_data: return {"url": pdf_data["label_url"]}
                if "url" in pdf_data: return {"url": pdf_data["url"]}
            else:
                errors.append(f"GET /v2/get-label-urls: {res_pdf.status_code} {res_pdf.text}")
    except Exception as e:
        errors.append(f"GET /v2/get-label-urls error: {str(e)}")

    # Try generating PDF via POST (docket/generate_label_pdf) with 'lrn' array
    gen_pdf_url = f"https://track.delhivery.com/docket/generate_label_pdf" if delhivery_env == "production" else f"https://staging-express.delhivery.com/docket/generate_label_pdf"
    try:
        async with httpx.AsyncClient() as client:
            res_gen = await client.post(gen_pdf_url, headers={"Authorization": f"Token {delhivery_token}", "Content-Type": "application/json"}, json={"lrn": [awb]})
            if res_gen.status_code == 200:
                gen_data = res_gen.json()
                if gen_data.get("download_url"): return {"url": gen_data["download_url"]}
                if gen_data.get("url"): return {"url": gen_data["url"]}
                if gen_data.get("data", {}).get("pdf_url"): return {"url": gen_data["data"]["pdf_url"]}
            else:
                errors.append(f"POST /docket/generate_label_pdf (lrn): {res_gen.status_code} {res_gen.text}")
    except Exception as e:
        errors.append(f"POST /docket/generate_label_pdf error: {str(e)}")
        
    # Try getting PDF directly from packing slip (format=pdf)
    url_pdf = f"https://track.delhivery.com/api/p/packing_slip?wbns={awb}&format=pdf" if delhivery_env == "production" else f"https://staging-express.delhivery.com/api/p/packing_slip?wbns={awb}&format=pdf"
    url_pdf_true = f"https://track.delhivery.com/api/p/packing_slip?wbns={awb}&pdf=True" if delhivery_env == "production" else f"https://staging-express.delhivery.com/api/p/packing_slip?wbns={awb}&pdf=True"
    
    try:
        async with httpx.AsyncClient() as client:
            # 1. Try format=pdf
            res_pdf2 = await client.get(url_pdf, headers={"Authorization": f"Token {delhivery_token}", "Accept": "application/pdf"})
            if res_pdf2.status_code == 200 and "application/pdf" in res_pdf2.headers.get("content-type", ""):
                return {"pdf_base64": base64.b64encode(res_pdf2.content).decode("utf-8")}
            
            # 2. Try pdf=True
            res_pdf3 = await client.get(url_pdf_true, headers={"Authorization": f"Token {delhivery_token}", "Accept": "application/pdf"})
            if res_pdf3.status_code == 200 and "application/pdf" in res_pdf3.headers.get("content-type", ""):
                return {"pdf_base64": base64.b64encode(res_pdf3.content).decode("utf-8")}
            elif res_pdf3.status_code == 200:
                json_data = res_pdf3.json()
                if "packages" in json_data and len(json_data["packages"]) > 0 and json_data["packages"][0].get("pdf_download_link"):
                    return {"url": json_data["packages"][0]["pdf_download_link"]}
            else:
                errors.append(f"GET /api/p/packing_slip?pdf=True: {res_pdf3.status_code} {res_pdf3.text}")
    except Exception as e:
        errors.append(f"GET /api/p/packing_slip error: {str(e)}")

    # Fallback to packing slip (JSON mode)
    url = f"https://track.delhivery.com/api/p/packing_slip?wbns={awb}" if delhivery_env == "production" else f"https://staging-express.delhivery.com/api/p/packing_slip?wbns={awb}"
    
    try:
        async with httpx.AsyncClient() as client:
            res = await client.get(url, headers={"Authorization": f"Token {delhivery_token}"})
            if res.status_code == 200:
                json_data = res.json()
                # Generate custom PDF from JSON data since Delhivery didn't provide a PDF
                try:
                    pdf_base64 = generate_custom_label_pdf(order, json_data)
                    return {"pdf_base64": pdf_base64}
                except Exception as e:
                    json_data["debug_errors"] = errors + [f"Custom PDF Error: {str(e)}"]
                    return json_data
            else:
                raise HTTPException(status_code=400, detail=f"Delhivery API Error: {res.text} | Errors: {errors}")
    except httpx.RequestError as e:
        raise HTTPException(status_code=500, detail=f"Failed to connect to Delhivery: {str(e)} | Errors: {errors}")


@app.post("/api/admin/orders/{order_id}/cancel-shipment")
async def cancel_delhivery_shipment(order_id: str):
    order = await orders_collection.find_one({"_id": ObjectId(order_id)})
    if not order or not order.get("tracking_number"):
        raise HTTPException(status_code=404, detail="Order or shipment not found")
        
    db_settings = await settings_collection.find_one({})
    delhivery_token = db_settings.get("delhivery_api_token") if db_settings else None
    awb = order.get("tracking_number")
    
    if not delhivery_token or delhivery_token == "mock_token":
        await orders_collection.update_one({"_id": ObjectId(order_id)}, {"$unset": {"tracking_number": "", "carrier": "", "delhivery_status": "", "pickup_scheduled": "", "pickup_id": ""}, "$set": {"status": "pending"}})
        return {"message": "Shipment cancelled (mock)"}
        
    delhivery_env = db_settings.get("delhivery_env", "sandbox")
    url = "https://track.delhivery.com/api/p/edit" if delhivery_env == "production" else "https://staging-express.delhivery.com/api/p/edit"
    
    payload = {
        "waybill": awb,
        "cancellation": True
    }
    
    try:
        async with httpx.AsyncClient() as client:
            res = await client.post(url, headers={"Authorization": f"Token {delhivery_token}", "Content-Type": "application/json"}, json=payload)
            if res.status_code == 200:
                await orders_collection.update_one({"_id": ObjectId(order_id)}, {"$unset": {"tracking_number": "", "carrier": "", "delhivery_status": "", "pickup_scheduled": "", "pickup_id": ""}, "$set": {"status": "pending"}})
                return {"message": "Shipment cancelled successfully"}
            else:
                raise HTTPException(status_code=400, detail=f"Delhivery API Error: {res.text}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to cancel shipment: {str(e)}")

async def apply_delhivery_status(awb: str, status_str: str, status_type: str = "", status_at: Optional[str] = None):
    """Store the latest Delhivery scan status on the order; mark it delivered once Delhivery says so."""
    update = {
        "delhivery_status": status_str,
        "delhivery_status_type": status_type or None,
        "delhivery_status_at": str(status_at) if status_at else None,
    }
    if status_type.upper() == "DL" and status_str.lower() == "delivered":
        update["status"] = "delivered"
    await orders_collection.update_one({"tracking_number": awb}, {"$set": update})

@app.post("/api/admin/orders/delhivery-status/sync")
async def sync_delhivery_statuses(current_user: dict = Depends(get_admin_user)):
    db_settings = await settings_collection.find_one({})
    delhivery_token = db_settings.get("delhivery_api_token") if db_settings else None
    if not delhivery_token or delhivery_token == "mock_token":
        return {"updated": 0, "statuses": {}}

    delhivery_env = db_settings.get("delhivery_env", "sandbox")
    base = "https://track.delhivery.com" if delhivery_env == "production" else "https://staging-express.delhivery.com"

    awbs = [
        o["tracking_number"]
        async for o in orders_collection.find(
            {"tracking_number": {"$nin": [None, ""]}, "is_deleted": {"$ne": True}, "status": {"$nin": ["delivered", "cancelled"]}},
            {"tracking_number": 1},
        )
    ]

    statuses = {}
    async with httpx.AsyncClient(timeout=20) as client:
        # Delhivery tracking API accepts up to 50 comma-separated waybills per call
        for i in range(0, len(awbs), 50):
            batch = awbs[i:i + 50]
            try:
                res = await client.get(
                    f"{base}/api/v1/packages/json/",
                    params={"waybill": ",".join(batch)},
                    headers={"Authorization": f"Token {delhivery_token}"},
                )
                if res.status_code != 200:
                    print(f"Delhivery tracking API error ({res.status_code}): {res.text}")
                    continue
                data = res.json()
            except Exception as e:
                print(f"Failed to fetch Delhivery tracking: {str(e)}")
                continue

            for entry in data.get("ShipmentData", []) or []:
                shipment = entry.get("Shipment", {}) if isinstance(entry, dict) else {}
                awb = shipment.get("AWB")
                status_obj = shipment.get("Status") or {}
                status_str = status_obj.get("Status") if isinstance(status_obj, dict) else None
                if not awb or not status_str:
                    continue
                await apply_delhivery_status(awb, status_str, status_obj.get("StatusType", ""), status_obj.get("StatusDateTime"))
                statuses[awb] = {
                    "delhivery_status": status_str,
                    "delhivery_status_type": status_obj.get("StatusType"),
                    "delhivery_status_at": status_obj.get("StatusDateTime"),
                }

    return {"updated": len(statuses), "statuses": statuses}

@app.post("/api/webhooks/delhivery")
async def delhivery_webhook(request: Request):
    try:
        payload = await request.json()
    except Exception as e:
        raise HTTPException(status_code=400, detail="Invalid JSON payload")
        
    print(f"Received Delhivery Webhook: {payload}")
    
    # Delhivery payload can be a single dict or a list of scans
    shipments = []
    if isinstance(payload, list):
        shipments = payload
    elif isinstance(payload, dict):
        if "Shipment" in payload:
            shipments = [payload]
        elif "shipments" in payload and isinstance(payload["shipments"], list):
            shipments = payload["shipments"]
        else:
            shipments = [payload]
            
    for item in shipments:
        # Extract Shipment details
        shipment_data = item.get("Shipment", item) if isinstance(item, dict) else {}
        if not isinstance(shipment_data, dict):
            continue
            
        awb = shipment_data.get("AWB") or shipment_data.get("waybill")
        if not awb:
            continue
            
        # Get status information
        status_obj = shipment_data.get("Status", {})
        status_str = ""
        status_type = ""
        instructions = ""
        
        if isinstance(status_obj, dict):
            status_str = status_obj.get("Status", "")
            status_type = status_obj.get("StatusType", "")
            instructions = status_obj.get("Instructions", "")
        elif isinstance(status_obj, str):
            status_str = status_obj
            
        # Also check direct status fields in case they are flattened
        if not status_str:
            status_str = shipment_data.get("Status", "")
        if not status_type:
            status_type = shipment_data.get("StatusType", "")

        if status_str:
            status_at = status_obj.get("StatusDateTime") if isinstance(status_obj, dict) else None
            await apply_delhivery_status(awb, status_str, status_type, status_at)

        # Check if the status indicates cancellation (CX is the standard Delhivery status code for cancellation)
        is_cancelled = (
            status_type.upper() == "CX" or
            status_str.lower() in ["cancelled", "cancel", "deleted", "delete"] or
            "cancel" in instructions.lower() or
            "delete" in instructions.lower()
        )
        
        if is_cancelled:
            order = await orders_collection.find_one({"tracking_number": awb})
            if order:
                if not order.get("is_deleted"):
                    await cancel_order_in_db(order)
                    print(f"Order {order.get('order_number')} (AWB: {awb}) soft-deleted via Delhivery Webhook")
                else:
                    print(f"Order {order.get('order_number')} (AWB: {awb}) already soft-deleted")
            else:
                print(f"Order with Delhivery AWB {awb} not found in database")
                
    return {"message": "Webhook processed successfully"}

# --- Reviews Routes ---
@app.get("/api/products/{product_id}/reviews", response_model=List[ReviewResponse])
async def get_product_reviews(product_id: str):
    reviews = await reviews_collection.find({"product_id": product_id}).sort("created_at", -1).to_list(100)
    return reviews

@app.post("/api/products/{product_id}/reviews", response_model=ReviewResponse)
async def create_product_review(product_id: str, review: ReviewCreate, order_id: str, current_user: dict = Depends(get_current_user)):
    # Check if order belongs to user and is delivered
    order = await orders_collection.find_one({"_id": ObjectId(order_id)})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if order.get("user_id") != current_user.get("email") and order.get("email") != current_user.get("email"):
        raise HTTPException(status_code=403, detail="Not authorized to review this order")
    if order.get("status") != "delivered":
        raise HTTPException(status_code=400, detail="Only delivered items can be reviewed")
        
    # Check if user already reviewed this product
    existing = await reviews_collection.find_one({"product_id": product_id, "user_email": current_user.get("email")})
    if existing:
        raise HTTPException(status_code=400, detail="You have already reviewed this product")
        
    new_review = {
        "product_id": product_id,
        "order_id": order_id,
        "user_name": current_user.get("name") or order.get("name", "Customer"),
        "user_email": current_user.get("email"),
        "rating": review.rating,
        "comment": review.comment,
        "created_at": datetime.now(timezone.utc)
    }
    result = await reviews_collection.insert_one(new_review)
    new_review["_id"] = result.inserted_id
    
    # Optional: recalculate product average rating
    all_reviews = await reviews_collection.find({"product_id": product_id}).to_list(1000)
    if all_reviews:
        avg_rating = sum(r.get("rating", 5) for r in all_reviews) / len(all_reviews)
        await products_collection.update_one(
            {"$or": [{"_id": ObjectId(product_id) if ObjectId.is_valid(product_id) else "invalid"}, {"id": product_id}]},
            {"$set": {"rating": round(avg_rating, 1)}}
        )
        
    return new_review

@app.get("/api/admin/reviews", response_model=List[ReviewResponse])
async def get_all_reviews(current_admin: dict = Depends(get_admin_user)):
    reviews = await reviews_collection.find({}).sort("created_at", -1).to_list(1000)
    return reviews

@app.post("/api/admin/reviews", response_model=ReviewResponse)
async def admin_create_review(review: dict, current_admin: dict = Depends(get_admin_user)):
    # Admin can add a manual review
    created_at_val = datetime.now(timezone.utc)
    if review.get("created_at"):
        try:
            if isinstance(review["created_at"], str):
                created_at_val = datetime.fromisoformat(review["created_at"].replace("Z", "+00:00"))
            else:
                created_at_val = review["created_at"]
        except Exception:
            pass

    new_review = {
        "product_id": review.get("product_id"),
        "order_id": review.get("order_id", "admin_added"),
        "user_name": review.get("user_name") or review.get("name", "Anonymous"),
        "name": review.get("name") or review.get("user_name", "Anonymous"),
        "user_email": review.get("user_email", "admin@luscentglow.com"),
        "rating": review.get("rating", 5),
        "title": review.get("title", ""),
        "comment": review.get("comment", ""),
        "images": review.get("images", []),
        "created_at": created_at_val
    }
    result = await reviews_collection.insert_one(new_review)
    new_review["_id"] = result.inserted_id
    return new_review


# --- Inventory Routes ---
@app.get("/api/admin/inventory", response_model=List[InventoryResponse])
async def get_inventory(current_admin: dict = Depends(get_admin_user)):
    cursor = inventory_collection.find({})
    inventory = []
    async for document in cursor:
        doc_resp = document.copy()
        doc_resp["current"] = doc_resp.get("available", 0) + doc_resp.get("reserved", 0)
        inventory.append(doc_resp)
    return inventory

@app.get("/api/admin/inventory/history", response_model=List[InventoryHistoryItem])
async def get_inventory_history(current_admin: dict = Depends(get_admin_user)):
    cursor = inventory_history_collection.find({}).sort("created_at", -1).limit(100)
    history = []
    async for document in cursor:
        history.append(document)
    return history

@app.post("/api/admin/inventory/{product_id}/adjust")
async def adjust_inventory(product_id: str, adjustment: InventoryAdjustment, current_admin: dict = Depends(get_admin_user)):
    valid_pools = ["available", "reserved", "marketing", "damaged"]
    if adjustment.pool not in valid_pools:
        raise HTTPException(status_code=400, detail="Invalid inventory pool")
        
    doc = await inventory_collection.find_one({"product_id": product_id})
    if not doc:
        # Create default
        doc = {"product_id": product_id, "available": 0, "reserved": 0, "marketing": 0, "damaged": 0}
        await inventory_collection.insert_one(doc)
        
    if adjustment.target_pool:
        if adjustment.target_pool not in valid_pools:
            raise HTTPException(status_code=400, detail="Invalid target pool")
            
        # We are moving stock from 'pool' to 'target_pool'
        if adjustment.amount <= 0:
            raise HTTPException(status_code=400, detail="Amount must be positive when moving stock")
            
        new_source_amount = doc.get(adjustment.pool, 0) - adjustment.amount
        if new_source_amount < 0:
            raise HTTPException(status_code=400, detail=f"Not enough stock in {adjustment.pool} to move")
            
        await inventory_collection.update_one(
            {"product_id": product_id},
            {"$inc": {adjustment.pool: -adjustment.amount, adjustment.target_pool: adjustment.amount}},
            upsert=True
        )
        
        await inventory_history_collection.insert_one({
            "product_id": product_id,
            "action": "move_stock",
            "pool": f"{adjustment.pool} -> {adjustment.target_pool}",
            "amount": adjustment.amount,
            "reason": adjustment.reason,
            "created_at": datetime.now(timezone.utc)
        })
        
    else:
        new_amount = doc.get(adjustment.pool, 0) + adjustment.amount
        if new_amount < 0:
            raise HTTPException(status_code=400, detail="Cannot result in negative inventory")
            
        await inventory_collection.update_one(
            {"product_id": product_id},
            {"$inc": {adjustment.pool: adjustment.amount}},
            upsert=True
        )
        
        # Record history
        history_item = {
            "product_id": product_id,
            "action": "manual_adjust",
            "pool": adjustment.pool,
            "amount": adjustment.amount,
            "reason": adjustment.reason,
            "created_at": datetime.now(timezone.utc)
        }
        await inventory_history_collection.insert_one(history_item)
    
    return {"message": "Inventory adjusted successfully"}


# --- Newsletter Subscription Route ---
class SubscribeRequest(BaseModel):
    email: str


def send_smtp_email_sync(msg, smtp_server, smtp_port, smtp_user, smtp_pass):
    context = ssl.create_default_context()
    server = smtplib.SMTP(smtp_server, int(smtp_port))
    if int(smtp_port) == 587:
        server.starttls(context=context)
    server.login(smtp_user, smtp_pass)
    server.send_message(msg)
    server.quit()


@app.post("/api/subscribe")
async def subscribe_newsletter(req: SubscribeRequest):
    # Save subscriber to collection if not already exists
    existing = await subscribers_collection.find_one({"email": req.email})
    if not existing:
        await subscribers_collection.insert_one({
            "email": req.email,
            "created_at": datetime.now(timezone.utc)
        })

    smtp_server = os.getenv("SMTP_HOST")
    smtp_port = os.getenv("SMTP_PORT", 587)
    smtp_user = os.getenv("SMTP_USER")
    smtp_pass = os.getenv("SMTP_PASS")
    sender_email = smtp_user
    
    if not all([smtp_server, smtp_user, smtp_pass]):
        print("Warning: SMTP credentials not set in .env. Email not sent.")
        return {"message": "Subscribed successfully (no email sent due to missing config)"}

    msg = EmailMessage()
    msg['Subject'] = "Welcome to the Luscent Glow Club!"
    msg['From'] = f"Luscent Glow <{sender_email}>"
    msg['To'] = req.email

    msg.set_content("Hello!\n\nThank you for subscribing to the Luscent Glow Club. You're on the list to receive dermatologist tips, science-backed skin tutorials, and exclusive access to new product releases.\n\nWe're excited to help you start your journey to healthy, glowing skin. Keep an eye on your inbox for expert skin tips and special offers!\nShop now: https://luscentglow.com/\n\nStay Radiant, Stay Protected,\nLuscent Glow Team")
    
    msg.add_alternative("""\
    <html>
      <body>
        <h2 style="color:#d97743;">Welcome to the Luscent Glow Club!</h2>
        <p>Hello!</p>
        <p>Thank you for subscribing. You're on the list to receive dermatologist tips, science-backed skin tutorials, and exclusive access to new product releases.</p>
        <p>We're excited to help you start your journey to healthy, glowing skin. Keep an eye on your inbox for expert skin tips and special offers!</p>
        <p>
          <a href="https://luscentglow.com/" style="display:inline-block; padding:10px 20px; background-color:#d97743; color:#ffffff; font-weight:bold; text-decoration:none; border-radius:5px; font-size:14px; margin-top:10px;">
            Shop Now
          </a>
        </p>
        <br/>
        <p>Stay Radiant, Stay Protected,<br/><b>Luscent Glow Team</b></p>
      </body>
    </html>
    """, subtype='html')

    try:
        await asyncio.to_thread(
            send_smtp_email_sync,
            msg,
            smtp_server,
            int(smtp_port),
            smtp_user,
            smtp_pass
        )
        print(f"Subscription email successfully sent to {req.email}")
    except Exception as e:
        print(f"Failed to send subscription email: {e}")
        raise HTTPException(status_code=500, detail="Failed to send email")
        
    return {"message": "Subscribed successfully"}

# --- Reviews Routes ---
@app.post("/api/reviews", response_model=ReviewResponse, status_code=status.HTTP_201_CREATED)
async def create_review(review_in: ReviewCreate, current_user: dict = Depends(get_current_user_optional)):
    review_dict = review_in.dict()
    review_dict["created_at"] = datetime.now(timezone.utc)
    
    existing = None
    if current_user:
        review_dict["user_id"] = str(current_user["_id"])
        review_dict["user_email"] = current_user.get("email")
        existing = await reviews_collection.find_one({
            "product_id": review_in.product_id,
            "$or": [
                {"user_id": str(current_user["_id"])},
                {"user_email": current_user.get("email")}
            ]
        })
        
    if existing:
        # Update existing review
        await reviews_collection.update_one(
            {"_id": existing["_id"]},
            {"$set": {
                "rating": review_in.rating,
                "title": review_in.title,
                "comment": review_in.comment,
                "images": review_in.images or [],
                "name": review_in.name or existing.get("name", "Customer"),
                "user_name": review_in.name or existing.get("user_name", "Customer"),
                "created_at": datetime.now(timezone.utc)
            }}
        )
        updated_review = await reviews_collection.find_one({"_id": existing["_id"]})
    else:
        # Insert new review
        result = await reviews_collection.insert_one(review_dict)
        review_dict["_id"] = result.inserted_id
        updated_review = review_dict

    # Update average rating and reviews count on the product
    cursor = reviews_collection.find({"product_id": review_in.product_id})
    reviews = []
    async for doc in cursor:
        reviews.append(doc)
    
    if reviews:
        avg_rating = sum(r["rating"] for r in reviews) / len(reviews)
        await products_collection.update_one(
            {"id": review_in.product_id},
            {"$set": {"rating": avg_rating}}
        )
        
    return updated_review

@app.get("/api/reviews/product/{product_id}", response_model=List[ReviewResponse])
async def get_product_reviews(product_id: str):
    cursor = reviews_collection.find({"product_id": product_id}).sort("created_at", -1)
    reviews = []
    async for doc in cursor:
        reviews.append(doc)
    return reviews

@app.put("/api/admin/reviews/{review_id}")
async def update_review(review_id: str, review_in: dict, current_user: dict = Depends(get_admin_user)):
    from bson import ObjectId
    
    query = {"$or": []}
    if ObjectId.is_valid(review_id):
        query["$or"].append({"_id": ObjectId(review_id)})
    query["$or"].append({"_id": review_id})
    query["$or"].append({"id": review_id})
    
    existing_review = await reviews_collection.find_one(query)
    if not existing_review:
        raise HTTPException(status_code=404, detail="Review not found")
        
    update_data = {k: v for k, v in review_in.items() if v is not None}
    if "created_at" in update_data and update_data["created_at"]:
        try:
            ca = update_data["created_at"]
            if isinstance(ca, str):
                ca_clean = ca.replace("Z", "+00:00")
                if "T" not in ca_clean:
                    ca_clean += "T12:00:00+00:00"
                update_data["created_at"] = datetime.fromisoformat(ca_clean)
        except Exception as e:
            print("Error parsing created_at:", e)

    if update_data:
        await reviews_collection.update_one({"_id": existing_review["_id"]}, {"$set": update_data})
        
    updated_review = await reviews_collection.find_one({"_id": existing_review["_id"]})
    
    # Recalculate average rating for target products
    target_product_ids = set([existing_review.get("product_id"), updated_review.get("product_id")])
    for pid in target_product_ids:
        if pid:
            cursor = reviews_collection.find({"product_id": pid})
            reviews = [r async for r in cursor]
            if reviews:
                avg_rating = sum(r.get("rating", 5) for r in reviews) / len(reviews)
                await products_collection.update_one(
                    {"$or": [{"id": pid}, {"_id": ObjectId(pid) if ObjectId.is_valid(pid) else "invalid"}]},
                    {"$set": {"rating": round(avg_rating, 1)}}
                )
                
    if "_id" in updated_review:
        updated_review["_id"] = str(updated_review["_id"])
    return updated_review

@app.delete("/api/admin/reviews/{review_id}")
async def delete_review(review_id: str, current_user: dict = Depends(get_admin_user)):
    from bson import ObjectId
    try:
        obj_id = ObjectId(review_id)
    except:
        obj_id = review_id
        
    # Get the product_id before deleting so we can update the average rating
    review = await reviews_collection.find_one({"_id": obj_id})
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")
        
    await reviews_collection.delete_one({"_id": obj_id})
    
    # Update product average rating
    product_id = review["product_id"]
    cursor = reviews_collection.find({"product_id": product_id})
    reviews = []
    async for doc in cursor:
        reviews.append(doc)
        
    if reviews:
        avg_rating = sum(r["rating"] for r in reviews) / len(reviews)
        await products_collection.update_one(
            {"id": product_id},
            {"$set": {"rating": avg_rating}}
        )
    else:
        # No reviews left, set back to default or 0
        await products_collection.update_one(
            {"id": product_id},
            {"$set": {"rating": 5.0}} # Default to 5.0
        )
        
    return {"message": "Review deleted"}

# --- Returns & Refunds ---
@app.get("/api/admin/returns", response_model=List[schemas.ReturnResponse])
async def get_returns(current_user: dict = Depends(get_admin_user)):
    cursor = returns_collection.find()
    returns = []
    async for doc in cursor:
        doc["id"] = str(doc["_id"])
        returns.append(doc)
    return returns

@app.post("/api/admin/returns", response_model=schemas.ReturnResponse)
async def create_return(return_data: schemas.ReturnCreate, current_user: dict = Depends(get_admin_user)):
    return_dict = return_data.dict()
    return_dict["created_at"] = datetime.utcnow()
    
    result = await returns_collection.insert_one(return_dict)
    return_dict["id"] = str(result.inserted_id)
    return return_dict

@app.put("/api/admin/returns/{return_id}")
async def update_return_status(return_id: str, return_update: schemas.ReturnUpdate, current_user: dict = Depends(get_admin_user)):
    from bson import ObjectId
    try:
        obj_id = ObjectId(return_id)
    except:
        obj_id = return_id

    update_data = {k: v for k, v in return_update.dict(exclude_unset=True).items() if v is not None}
    
    if not update_data:
        return {"message": "No fields to update"}
        
    result = await returns_collection.update_one(
        {"_id": obj_id},
        {"$set": update_data}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Return record not found")
        
    return {"message": "Return record updated successfully"}

# --- Testimonials (Google Drive link -> Cloudinary) ---
def _testimonial_id_query(testimonial_id: str) -> dict:
    conditions = [{"_id": testimonial_id}, {"id": testimonial_id}]
    try:
        conditions.insert(0, {"_id": ObjectId(testimonial_id)})
    except Exception:
        pass
    return {"$or": conditions}

def _validated_drive_file_id(drive_url: str) -> str:
    file_id = cloudinary_videos.extract_drive_file_id(drive_url)
    if not file_id:
        raise HTTPException(
            status_code=400,
            detail="Fakt Google Drive file link j chale (https://drive.google.com/file/d/<ID>/view ke ?id=<ID>).",
        )
    return file_id

async def _ensure_unique_drive_file(file_id: str, exclude_id=None):
    query = {"drive_file_id": file_id}
    if exclude_id is not None:
        query["_id"] = {"$ne": exclude_id}
    if await testimonials_collection.find_one(query, {"_id": 1}):
        raise HTTPException(status_code=409, detail="Aa Drive video valo testimonial pehla thi chhe.")

def _admin_testimonial(doc: dict) -> dict:
    doc["id"] = str(doc["_id"])
    return doc

@app.get("/api/testimonials", response_model=List[schemas.PublicTestimonialResponse])
async def get_testimonials(product_id: Optional[str] = None):
    """Public: only ready videos, never the Drive link."""
    query = {"is_active": {"$ne": False}, "status": "ready", "video_url": {"$nin": [None, ""]}}
    if product_id:
        query["product_ids"] = product_id
    projection = {"title": 1, "video_url": 1, "thumbnail_url": 1}
    cursor = testimonials_collection.find(query, projection).sort("display_order", 1)
    return [
        {"id": str(doc["_id"]), "title": doc.get("title"), "video_url": doc["video_url"], "thumbnail_url": doc.get("thumbnail_url")}
        async for doc in cursor
    ]

@app.get("/api/admin/testimonials", response_model=List[schemas.TestimonialResponse])
async def get_admin_testimonials(current_user: dict = Depends(get_admin_user)):
    cursor = testimonials_collection.find({}).sort("display_order", 1)
    return [_admin_testimonial(doc) async for doc in cursor]

@app.post("/api/admin/testimonials", response_model=schemas.TestimonialResponse)
async def create_testimonial(testimonial_data: schemas.TestimonialCreate, background_tasks: BackgroundTasks, current_user: dict = Depends(get_admin_user)):
    file_id = _validated_drive_file_id(testimonial_data.drive_url)
    await _ensure_unique_drive_file(file_id)

    test_dict = testimonial_data.dict()
    test_dict.update({
        "drive_url": testimonial_data.drive_url.strip(),
        "drive_file_id": file_id,
        "cloudinary_public_id": None,
        "status": "processing",
        "video_url": None,
        "thumbnail_url": None,
        "error": None,
        "created_at": datetime.utcnow(),
    })
    result = await testimonials_collection.insert_one(test_dict)
    background_tasks.add_task(cloudinary_videos.process_testimonial_video, testimonials_collection, result.inserted_id, file_id)
    return _admin_testimonial(test_dict)

@app.put("/api/admin/testimonials/{testimonial_id}")
async def update_testimonial(testimonial_id: str, testimonial_update: schemas.TestimonialUpdate, background_tasks: BackgroundTasks, current_user: dict = Depends(get_admin_user)):
    existing = await testimonials_collection.find_one(_testimonial_id_query(testimonial_id))
    if not existing:
        raise HTTPException(status_code=404, detail="Testimonial not found")

    update_data = {k: v for k, v in testimonial_update.dict(exclude_unset=True).items() if v is not None}
    if not update_data:
        return {"message": "No fields to update"}

    new_file_id = None
    if "drive_url" in update_data:
        file_id = _validated_drive_file_id(update_data["drive_url"])
        update_data["drive_url"] = update_data["drive_url"].strip()
        if file_id != existing.get("drive_file_id"):
            await _ensure_unique_drive_file(file_id, exclude_id=existing["_id"])
            new_file_id = file_id
            update_data.update({
                "drive_file_id": file_id,
                "cloudinary_public_id": None,
                "status": "processing",
                "video_url": None,
                "thumbnail_url": None,
                "error": None,
            })

    await testimonials_collection.update_one({"_id": existing["_id"]}, {"$set": update_data})

    if new_file_id:
        # Video changed: remove the old one from Cloudinary and process the new link
        background_tasks.add_task(cloudinary_videos.delete_from_cloudinary, existing.get("cloudinary_public_id"))
        background_tasks.add_task(cloudinary_videos.process_testimonial_video, testimonials_collection, existing["_id"], new_file_id)
        return {"message": "Testimonial updated; new video is processing", "status": "processing"}

    return {"message": "Testimonial updated successfully"}

@app.post("/api/admin/testimonials/{testimonial_id}/retry")
async def retry_testimonial_video(testimonial_id: str, background_tasks: BackgroundTasks, current_user: dict = Depends(get_admin_user)):
    existing = await testimonials_collection.find_one(_testimonial_id_query(testimonial_id))
    if not existing:
        raise HTTPException(status_code=404, detail="Testimonial not found")
    # Old (not yet migrated) rows kept the Drive link in video_url
    drive_url = existing.get("drive_url") or existing.get("video_url") or ""
    file_id = existing.get("drive_file_id") or _validated_drive_file_id(drive_url)
    await _ensure_unique_drive_file(file_id, exclude_id=existing["_id"])

    update = {"drive_url": drive_url, "drive_file_id": file_id, "status": "processing", "error": None}
    if not existing.get("status"):
        update.update({"video_url": None, "thumbnail_url": None})
    await testimonials_collection.update_one({"_id": existing["_id"]}, {"$set": update})
    background_tasks.add_task(cloudinary_videos.process_testimonial_video, testimonials_collection, existing["_id"], file_id)
    return {"message": "Retry started", "status": "processing"}

@app.delete("/api/admin/testimonials/{testimonial_id}")
async def delete_testimonial(testimonial_id: str, current_user: dict = Depends(get_admin_user)):
    existing = await testimonials_collection.find_one(_testimonial_id_query(testimonial_id))
    if not existing:
        raise HTTPException(status_code=404, detail="Testimonial not found")

    await cloudinary_videos.delete_from_cloudinary(existing.get("cloudinary_public_id"))
    await testimonials_collection.delete_one({"_id": existing["_id"]})
    return {"message": "Testimonial deleted successfully"}

@app.post("/api/cloudinary/webhook")
async def cloudinary_webhook(request: Request):
    """Cloudinary eager-transformation notifications (set CLOUDINARY_NOTIFICATION_URL to this URL)."""
    body = (await request.body()).decode("utf-8")
    timestamp = request.headers.get("X-Cld-Timestamp", "")
    signature = request.headers.get("X-Cld-Signature", "")
    if not cloudinary_videos.verify_webhook(body, timestamp, signature):
        raise HTTPException(status_code=401, detail="Invalid signature")
    try:
        payload = json.loads(body)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid JSON")
    await cloudinary_videos.handle_eager_notification(testimonials_collection, payload)
    return {"ok": True}

# --- Serve Frontend ---
dist_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../frontend/dist")
if os.path.exists(dist_path):
    # Mount assets directory directly
    assets_path = os.path.join(dist_path, "assets")
    if os.path.exists(assets_path):
        app.mount("/assets", StaticFiles(directory=assets_path), name="assets")
        
    @app.get("/{full_path:path}")
    async def serve_frontend(full_path: str):
        # Ignore API routes
        if full_path.startswith("api/"):
            from fastapi import HTTPException
            raise HTTPException(status_code=404, detail="Not Found")
            
        # If the file exists in dist, serve it
        file_path = os.path.join(dist_path, full_path)
        if full_path and os.path.isfile(file_path):
            return FileResponse(file_path)
            
        # Fallback to index.html for React Router
        index_path = os.path.join(dist_path, "index.html")
        if os.path.exists(index_path):
            return FileResponse(index_path)
        return {"detail": "Frontend not built"}




