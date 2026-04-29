"""
UrbanBite F&B Analytics — Synthetic Operational Data Generator
Generates ~500K realistic restaurant transaction records across 15 Vietnamese outlets
Run: python generate_data.py
"""

import pandas as pd
import numpy as np
from datetime import date, timedelta
import os, random, math

RNG = np.random.default_rng(42)
random.seed(42)

OUT = "data/raw"
os.makedirs(OUT, exist_ok=True)

START = date(2024, 1, 1)
END   = date(2025, 12, 31)
DATES = pd.date_range(START, END, freq="D")

# ─────────────────────────────────────────────
# 1. RESTAURANTS
# ─────────────────────────────────────────────
restaurants = pd.DataFrame([
    ("R01","UrbanBite Ben Thanh",       "Ho Chi Minh City","District 1",   "12 Le Loi, Ben Thanh Ward",          "Dine-in/Delivery",  80, "2022-03-15","Nguyen Thi Lan",  1.55),
    ("R02","UrbanBite Vo Van Tan",      "Ho Chi Minh City","District 3",   "45 Vo Van Tan, Ward 6",               "Dine-in/Delivery",  60, "2022-06-01","Nguyen Thi Lan",  1.00),
    ("R03","UrbanBite Phu My Hung",     "Ho Chi Minh City","District 7",   "15 Nguyen Luong Bang, Tan Phong",     "Dine-in/Delivery", 100, "2022-09-20","Nguyen Thi Lan",  1.35),
    ("R04","UrbanBite Binh Thanh",      "Ho Chi Minh City","Binh Thanh",   "78 Dinh Tien Hoang, Ward 3",          "Delivery/Takeaway", 30, "2023-01-10","Tran Van Duc",    0.68),
    ("R05","UrbanBite Phu Nhuan",       "Ho Chi Minh City","Phu Nhuan",    "22 Hoang Van Thu, Ward 8",            "Dine-in/Delivery",  50, "2023-03-05","Tran Van Duc",    0.88),
    ("R06","UrbanBite Ly Thuong Kiet",  "Ho Chi Minh City","District 10",  "33 Ly Thuong Kiet, Ward 7",           "Dine-in/Delivery",  70, "2023-05-15","Tran Van Duc",    0.82),
    ("R07","UrbanBite Vincom Thu Duc",  "Ho Chi Minh City","Thu Duc",      "B1-01 Vincom Mega Mall, Thu Duc",     "Dine-in/Delivery", 120, "2023-08-01","Le Minh Quan",    1.42),
    ("R08","UrbanBite VSIP Binh Duong", "Ho Chi Minh City","Binh Duong",   "20 My Phuoc–Tan Van Rd, VSIP II",    "Dine-in/Takeaway",  90, "2023-11-01","Le Minh Quan",    0.98),
    ("R09","UrbanBite Nguyen Hue",      "Ho Chi Minh City","District 1",   "65 Nguyen Hue Walking Street",        "Dine-in/Delivery", 150, "2024-02-14","Nguyen Thi Lan",  1.25),
    ("R10","UrbanBite Hoan Kiem",       "Hanoi",           "Hoan Kiem",    "5 Dinh Le, Trang Tien",               "Dine-in/Delivery",  80, "2022-10-01","Pham Thi Thu",    1.18),
    ("R11","UrbanBite Cau Giay",        "Hanoi",           "Cau Giay",     "102 Cau Giay, Dich Vong Ward",        "Dine-in/Delivery",  70, "2023-02-20","Pham Thi Thu",    0.97),
    ("R12","UrbanBite Tay Ho Westlake", "Hanoi",           "Tay Ho",       "12 To Ngoc Van, Quang An",            "Dine-in/Delivery",  90, "2023-07-01","Pham Thi Thu",    1.10),
    ("R13","UrbanBite Long Bien",       "Hanoi",           "Long Bien",    "45 Nguyen Van Cu, Gia Thuy",          "Delivery/Takeaway", 40, "2024-01-15","Pham Thi Thu",    0.62),
    ("R14","UrbanBite Hai Chau",        "Da Nang",         "Hai Chau",     "18 Bach Dang, Thach Thang Ward",      "Dine-in/Delivery",  60, "2023-04-01","Vo Thanh Nam",    0.78),
    ("R15","UrbanBite Dragon Bridge",   "Da Nang",         "Son Tra",      "8 Tran Hung Dao, An Hai Bac",         "Dine-in/Delivery",  75, "2023-09-15","Vo Thanh Nam",    0.92),
], columns=["restaurant_id","name","city","district","address","format",
            "seating_capacity","opening_date","area_manager","perf_multiplier"])

restaurants.to_csv(f"{OUT}/restaurants.csv", index=False)
print(f"✓ restaurants.csv  ({len(restaurants)} rows)")

# ─────────────────────────────────────────────
# 2. MENU ITEMS
# ─────────────────────────────────────────────
MENU_RAW = [
    # (item_id, name, category, subcategory, price_vnd, cost_vnd, prep_min, calories, is_active, launched)
    # BURGERS & SANDWICHES
    ("M001","Classic Beef Burger",       "Burgers","Classic",      89000, 28000, 5, 520, True, "2022-01-01"),
    ("M002","Double Smash Burger",       "Burgers","Premium",     139000, 46000, 6, 780, True, "2022-01-01"),
    ("M003","Crispy Chicken Burger",     "Burgers","Chicken",      95000, 29000, 6, 560, True, "2022-01-01"),
    ("M004","BBQ Bacon Burger",          "Burgers","Premium",     145000, 50000, 7, 820, True, "2022-06-01"),
    ("M005","Spicy Jalapeño Burger",     "Burgers","Spicy",        99000, 32000, 5, 590, True, "2022-06-01"),
    ("M006","Mushroom Swiss Burger",     "Burgers","Premium",     135000, 44000, 6, 700, True, "2023-01-01"),
    ("M007","Grilled Chicken Sandwich",  "Burgers","Chicken",      89000, 27000, 6, 480, True, "2022-01-01"),
    ("M008","Fish Fillet Burger",        "Burgers","Seafood",      95000, 30000, 6, 510, True, "2022-01-01"),
    ("M009","Veggie Burger",             "Burgers","Vegetarian",   85000, 25000, 5, 440, True, "2023-06-01"),
    ("M010","Truffle Wagyu Burger",      "Burgers","Premium",     195000, 85000, 8, 920, True, "2024-03-01"),
    # PIZZA
    ("M011","Margherita Pizza (M)",      "Pizza","Classic",        99000, 30000, 12, 680, True, "2022-01-01"),
    ("M012","Pepperoni Pizza (M)",       "Pizza","Classic",       115000, 35000, 12, 780, True, "2022-01-01"),
    ("M013","BBQ Chicken Pizza (M)",     "Pizza","Chicken",       125000, 38000, 13, 820, True, "2022-01-01"),
    ("M014","Seafood Delight Pizza (M)", "Pizza","Seafood",       135000, 42000, 14, 750, True, "2022-06-01"),
    ("M015","Truffle Mushroom Pizza (M)","Pizza","Premium",       155000, 52000, 14, 810, True, "2023-01-01"),
    ("M016","Spicy Beef Pizza (M)",      "Pizza","Spicy",         119000, 37000, 12, 800, True, "2022-01-01"),
    ("M017","Four Cheese Pizza (M)",     "Pizza","Vegetarian",    129000, 40000, 13, 860, True, "2022-06-01"),
    ("M018","Pepperoni Pizza (L)",       "Pizza","Classic",       175000, 52000, 14, 1200,True, "2022-01-01"),
    ("M019","BBQ Chicken Pizza (L)",     "Pizza","Chicken",       189000, 58000, 15, 1280,True, "2022-01-01"),
    ("M020","Margherita Pizza (L)",      "Pizza","Classic",       149000, 45000, 14, 1050,True, "2022-01-01"),
    # FRIED CHICKEN
    ("M021","2pc Fried Chicken",         "Fried Chicken","Original", 79000, 24000, 8, 580, True, "2022-01-01"),
    ("M022","4pc Fried Chicken",         "Fried Chicken","Original",139000, 42000, 9, 1120,True, "2022-01-01"),
    ("M023","Spicy Fried Chicken 2pc",   "Fried Chicken","Spicy",   85000, 26000, 8, 610, True, "2022-01-01"),
    ("M024","Crispy Tenders 5pc",        "Fried Chicken","Tenders", 95000, 29000, 7, 520, True, "2022-06-01"),
    ("M025","Chicken Wings 6pc",         "Fried Chicken","Wings",  105000, 32000, 9, 680, True, "2022-06-01"),
    ("M026","Chicken Wings 12pc",        "Fried Chicken","Wings",  189000, 58000, 10,1360,True, "2022-06-01"),
    ("M027","Honey Garlic Tenders 5pc",  "Fried Chicken","Tenders",105000, 33000, 8, 560, True, "2023-01-01"),
    # SIDES
    ("M028","French Fries (S)",          "Sides","Fries",          35000,  8000, 3, 270, True, "2022-01-01"),
    ("M029","French Fries (L)",          "Sides","Fries",          49000, 11000, 3, 420, True, "2022-01-01"),
    ("M030","Loaded Cheese Fries",       "Sides","Fries",          65000, 18000, 4, 550, True, "2022-06-01"),
    ("M031","Onion Rings",               "Sides","Rings",          49000, 14000, 4, 380, True, "2022-01-01"),
    ("M032","Coleslaw",                  "Sides","Salad",          29000,  7000, 2, 160, True, "2022-01-01"),
    ("M033","Garden Salad",              "Sides","Salad",          45000, 12000, 3, 120, True, "2022-06-01"),
    ("M034","Corn on the Cob",           "Sides","Other",          35000,  9000, 5, 210, True, "2022-01-01"),
    ("M035","Mashed Potato",             "Sides","Other",          39000, 10000, 3, 280, True, "2022-01-01"),
    ("M036","Mac & Cheese",              "Sides","Other",          49000, 14000, 4, 380, True, "2023-01-01"),
    # BEVERAGES
    ("M037","Coca-Cola (M)",             "Beverages","Soft Drink",  29000,  5000, 1, 150, True, "2022-01-01"),
    ("M038","Coca-Cola (L)",             "Beverages","Soft Drink",  39000,  7000, 1, 220, True, "2022-01-01"),
    ("M039","Pepsi (M)",                 "Beverages","Soft Drink",  29000,  5000, 1, 150, True, "2022-01-01"),
    ("M040","Sprite (M)",                "Beverages","Soft Drink",  29000,  5000, 1, 140, True, "2022-01-01"),
    ("M041","Iced Tea (M)",              "Beverages","Tea",         35000,  7000, 2, 80,  True, "2022-01-01"),
    ("M042","Lemon Iced Tea (M)",        "Beverages","Tea",         39000,  8000, 2, 90,  True, "2022-06-01"),
    ("M043","Strawberry Milkshake",      "Beverages","Milkshake",   55000, 16000, 3, 420, True, "2022-01-01"),
    ("M044","Chocolate Milkshake",       "Beverages","Milkshake",   55000, 16000, 3, 450, True, "2022-01-01"),
    ("M045","Vanilla Milkshake",         "Beverages","Milkshake",   55000, 16000, 3, 410, True, "2022-01-01"),
    ("M046","Fresh Orange Juice",        "Beverages","Juice",       59000, 15000, 3, 130, True, "2022-06-01"),
    ("M047","Mineral Water (500ml)",     "Beverages","Water",       15000,  3000, 1, 0,   True, "2022-01-01"),
    ("M048","Iced Coffee",               "Beverages","Coffee",      45000, 10000, 3, 120, True, "2022-06-01"),
    ("M049","Vietnamese Milk Coffee",    "Beverages","Coffee",      49000, 11000, 3, 180, True, "2023-01-01"),
    # COMBO MEALS
    ("M050","Classic Combo (Burger+Fries+Drink)", "Combo","Classic",   129000, 41000, 6, 940, True, "2022-01-01"),
    ("M051","Chicken Combo (Chx+Fries+Drink)",    "Combo","Chicken",   135000, 43000, 7, 990, True, "2022-01-01"),
    ("M052","Family Box (4pc Chx+2L Fries+4Drinks)","Combo","Family",  389000,122000,12,3200,True, "2022-01-01"),
    ("M053","Pizza Meal (M Pizza+Drink)",          "Combo","Pizza",    149000, 42000,13, 830, True, "2022-01-01"),
    ("M054","Double Date Box (2Burgers+2Fries+2Drinks)","Combo","Sharing",249000,78000, 8,1860,True,"2022-06-01"),
    ("M055","Solo Lunch Deal (Burger+Fries)",      "Combo","Value",    109000, 36000, 6, 820, True, "2023-01-01"),
    ("M056","Chicken Bucket 8pc+2Sides",           "Combo","Family",   289000, 90000,12,2600,True, "2022-01-01"),
    ("M057","Wings Party Pack 18pc",               "Combo","Sharing",  329000,100000,12,2900,True, "2022-06-01"),
    # DESSERTS
    ("M058","Chocolate Lava Cake",       "Desserts","Cake",         59000, 15000, 5, 380, True, "2022-01-01"),
    ("M059","Ice Cream Sundae",          "Desserts","Ice Cream",    45000, 10000, 2, 310, True, "2022-01-01"),
    ("M060","Churros (3pc)",             "Desserts","Pastry",       49000, 11000, 4, 290, True, "2022-06-01"),
    ("M061","Brownie",                   "Desserts","Cake",         39000,  9000, 2, 340, True, "2022-01-01"),
    ("M062","Apple Pie",                 "Desserts","Pastry",       35000,  8000, 2, 240, True, "2022-01-01"),
    ("M063","Banana Split",              "Desserts","Ice Cream",    65000, 17000, 3, 450, True, "2023-01-01"),
    # SEASONAL / LIMITED
    ("M064","Tet Special Rice Box",      "Seasonal","Tet",         149000, 55000, 10,680, True, "2024-01-20"),
    ("M065","Summer BBQ Burger",         "Seasonal","Summer",       109000, 36000, 6, 640, True, "2024-06-01"),
    ("M066","Pho-Flavoured Burger",      "Seasonal","Local Fusion", 119000, 40000, 6, 610, True, "2024-09-01"),
    ("M067","Matcha Milkshake",          "Seasonal","Summer",        59000, 17000, 3, 390, True, "2024-06-01"),
    # SAUCES & EXTRAS
    ("M068","Extra Sauce Pack",          "Extras","Sauce",           10000,  2000, 1, 30,  True, "2022-01-01"),
    ("M069","Extra Cheese",              "Extras","Topping",         15000,  4000, 1, 80,  True, "2022-01-01"),
    ("M070","Extra Patty",               "Extras","Topping",         39000, 14000, 2, 220, True, "2022-01-01"),
]

menu_items = pd.DataFrame(MENU_RAW, columns=[
    "item_id","item_name","category","subcategory",
    "price_vnd","cost_vnd","prep_time_min","calories",
    "is_active","launch_date"
])
menu_items["contribution_margin"] = menu_items["price_vnd"] - menu_items["cost_vnd"]
menu_items["food_cost_pct"] = (menu_items["cost_vnd"] / menu_items["price_vnd"]).round(3)

menu_items.to_csv(f"{OUT}/menu_items.csv", index=False)
print(f"✓ menu_items.csv   ({len(menu_items)} rows)")

# ─────────────────────────────────────────────
# 3. CUSTOMERS
# ─────────────────────────────────────────────
N_CUSTOMERS = 28000

first_names = ["An","Binh","Chi","Dung","Giang","Ha","Hoa","Hieu","Hung","Khanh",
               "Lan","Linh","Long","Mai","Minh","Nam","Ngoc","Phuong","Quang","Thanh",
               "Thu","Thuy","Trang","Trung","Tuan","Uyen","Van","Vy","Xuan","Yen",
               "Anh","Bao","Cuc","Dat","Duc","Hanh","Lam","My","Nhi","Phuc"]
last_names  = ["Nguyen","Tran","Le","Pham","Hoang","Huynh","Phan","Vu","Dang","Bui",
               "Do","Ho","Ngo","Duong","Ly","Dinh","Dao","Truong","Trinh","Vo"]

rng_c = np.random.default_rng(99)
cust_ids = [f"C{str(i+1).zfill(6)}" for i in range(N_CUSTOMERS)]

reg_dates = pd.date_range("2023-01-01", "2025-10-31", periods=N_CUSTOMERS)
reg_dates = reg_dates + pd.to_timedelta(rng_c.integers(0, 10, N_CUSTOMERS), unit="D")

cities_dist = rng_c.choice(["Ho Chi Minh City","Hanoi","Da Nang","Other"],
                            size=N_CUSTOMERS, p=[0.58, 0.25, 0.10, 0.07])
genders = rng_c.choice(["Male","Female","Prefer not to say"], size=N_CUSTOMERS, p=[0.44,0.50,0.06])
age_groups = rng_c.choice(["18-24","25-34","35-44","45-54","55+"],
                           size=N_CUSTOMERS, p=[0.28, 0.38, 0.20, 0.10, 0.04])
channels = rng_c.choice(["GrabFood","ShopeeFood","Direct App","Walk-in"],
                         size=N_CUSTOMERS, p=[0.35, 0.28, 0.22, 0.15])

fn = [random.choice(first_names) for _ in range(N_CUSTOMERS)]
ln = [random.choice(last_names)  for _ in range(N_CUSTOMERS)]

customers = pd.DataFrame({
    "customer_id":        cust_ids,
    "full_name":          [f"{ln[i]} {fn[i]}" for i in range(N_CUSTOMERS)],
    "gender":             genders,
    "age_group":          age_groups,
    "city":               cities_dist,
    "registration_date":  [str(d.date()) for d in reg_dates],
    "preferred_channel":  channels,
    "is_loyalty_member":  rng_c.choice([True, False], size=N_CUSTOMERS, p=[0.62, 0.38]),
    "loyalty_tier":       rng_c.choice(["Bronze","Silver","Gold","Platinum"],
                                        size=N_CUSTOMERS, p=[0.45, 0.30, 0.18, 0.07]),
})

customers.to_csv(f"{OUT}/customers.csv", index=False)
print(f"✓ customers.csv    ({len(customers)} rows)")

# ─────────────────────────────────────────────
# 4. STAFF
# ─────────────────────────────────────────────
ROLES = {
    "Restaurant Manager": (18_000_000, 25_000_000),
    "Assistant Manager":  (12_000_000, 16_000_000),
    "Shift Supervisor":   ( 9_000_000, 12_000_000),
    "Kitchen Lead":       ( 9_500_000, 13_000_000),
    "Chef":               ( 8_500_000, 12_000_000),
    "Crew Member":        ( 6_500_000,  8_500_000),
    "Cashier":            ( 6_500_000,  8_000_000),
    "Delivery Rider":     ( 7_000_000,  9_000_000),
    "Cleaner":            ( 5_500_000,  6_500_000),
}

staff_rows = []
sid = 1
for _, r in restaurants.iterrows():
    rid = r["restaurant_id"]
    cap = r["seating_capacity"]
    n_crew    = max(6, cap // 10)
    n_kitchen = max(3, cap // 18)
    role_counts = {
        "Restaurant Manager": 1, "Assistant Manager": 1,
        "Shift Supervisor": 2,   "Kitchen Lead": 1,
        "Chef": n_kitchen,       "Crew Member": n_crew,
        "Cashier": 2,            "Delivery Rider": 3,
        "Cleaner": 2,
    }
    for role, cnt in role_counts.items():
        lo, hi = ROLES[role]
        for _ in range(cnt):
            hire = pd.Timestamp(r["opening_date"]) + pd.Timedelta(days=random.randint(0, 60))
            staff_rows.append({
                "staff_id":      f"S{str(sid).zfill(4)}",
                "restaurant_id": rid,
                "full_name":     f"{random.choice(last_names)} {random.choice(first_names)}",
                "role":          role,
                "hire_date":     str(hire.date()),
                "monthly_salary_vnd": random.randint(lo // 1_000_000, hi // 1_000_000) * 1_000_000,
                "is_active":     random.random() > 0.08,
            })
            sid += 1

staff = pd.DataFrame(staff_rows)
staff.to_csv(f"{OUT}/staff.csv", index=False)
print(f"✓ staff.csv        ({len(staff)} rows)")

# ─────────────────────────────────────────────
# 5. ORDERS + ORDER ITEMS  (core fact tables)
# ─────────────────────────────────────────────
print("  Generating orders … (this takes ~30 s)")

CHANNELS = ["GrabFood","ShopeeFood","Direct App","Walk-in","Phone"]
CHANNEL_W = [0.35, 0.25, 0.18, 0.17, 0.05]
ORDER_TYPES_BY_CH = {
    "GrabFood":   "Delivery",
    "ShopeeFood": "Delivery",
    "Direct App": "Delivery",
    "Walk-in":    "Dine-in",
    "Phone":      "Takeaway",
}
PAY_METHODS = ["Cash","Momo","ZaloPay","VNPay","Bank Card","GrabPay"]
PAY_W       = [0.18, 0.28, 0.15, 0.18, 0.12, 0.09]

# Hour weights — realistic QSR peak pattern
HOUR_W = np.array([
    0.2,0.1,0.1,0.1,0.1,0.2,  # 00-05
    0.4,1.0,2.5,4.5,7.5,9.5,  # 06-11
    11.,9.5,7.0,5.0,4.5,6.5,  # 12-17
    10.,10.,8.0,6.0,4.0,2.5,  # 18-23
])
HOUR_W = HOUR_W / HOUR_W.sum()

# Weekday multipliers (Mon=0 … Sun=6)
DAY_W = [0.80, 0.82, 0.85, 0.88, 1.10, 1.30, 1.25]

# Monthly multipliers (Tet boost Jan/Feb, summer Jun-Aug)
MONTH_W = {1:1.15, 2:1.30, 3:0.95, 4:0.95, 5:1.00,
           6:1.10, 7:1.12, 8:1.08, 9:0.98, 10:0.95,
           11:1.05, 12:1.20}

# Item popularity weights (Pareto: top 30% items ≈ 70% of orders)
ITEM_POP = np.ones(len(menu_items))
ITEM_POP[:15]  *= 4.0   # burgers & pizza — most popular
ITEM_POP[20:27]*= 2.5   # fried chicken
ITEM_POP[27:36]*= 2.0   # sides
ITEM_POP[36:49]*= 3.0   # beverages (high attach rate)
ITEM_POP[49:57]*= 3.5   # combos — very popular
ITEM_POP[57:63]*= 1.2   # desserts
ITEM_POP[63:67]*= 0.4   # seasonal (limited time)
ITEM_POP[67:]  *= 0.8   # extras
ITEM_POP /= ITEM_POP.sum()

item_ids  = menu_items["item_id"].values
item_prices = menu_items["price_vnd"].values
item_costs  = menu_items["cost_vnd"].values

# Base daily orders per restaurant (before multipliers)
BASE_ORDERS = 55

all_orders, all_items = [], []
order_num = 1

restaurant_list = restaurants.to_dict("records")
cust_id_arr = customers["customer_id"].values
rng2 = np.random.default_rng(7)

for dt in DATES:
    mw = MONTH_W.get(dt.month, 1.0)
    dw = DAY_W[dt.dayofweek]
    day_str = str(dt.date())

    for r in restaurant_list:
        rid = r["restaurant_id"]
        # Only generate from opening date
        if pd.Timestamp(r["opening_date"]) > dt:
            continue

        perf = r["perf_multiplier"]
        n_orders = int(round(BASE_ORDERS * perf * mw * dw * rng2.uniform(0.85, 1.15)))
        n_orders = max(n_orders, 1)

        hours = rng2.choice(24, size=n_orders, p=HOUR_W)
        minutes = rng2.integers(0, 60, size=n_orders)
        channels_arr = rng2.choice(CHANNELS, size=n_orders, p=CHANNEL_W)

        # ~35% of orders come from known customers
        n_known = int(n_orders * 0.35)
        n_anon  = n_orders - n_known
        cids = list(rng2.choice(cust_id_arr, size=n_known, replace=True)) + [None] * n_anon
        random.shuffle(cids)

        for i in range(n_orders):
            ch = channels_arr[i]
            otype = ORDER_TYPES_BY_CH[ch]
            discount_pct = 0
            if rng2.random() < 0.18:   # 18% of orders have a promo
                discount_pct = rng2.choice([5, 10, 15, 20, 25])

            # Delivery fee
            delivery_fee = 0
            if otype == "Delivery":
                delivery_fee = rng2.integers(10, 35) * 1000

            oid = f"ORD{str(order_num).zfill(8)}"
            order_num += 1
            order_time = f"{day_str} {int(hours[i]):02d}:{int(minutes[i]):02d}:00"

            # Number of line items per order (1-5, mode=2)
            n_lines = rng2.choice([1,2,3,4,5], p=[0.20,0.35,0.25,0.12,0.08])
            chosen_items = rng2.choice(len(item_ids), size=n_lines, replace=False, p=ITEM_POP)

            subtotal = 0
            for ci in chosen_items:
                qty = 1 if rng2.random() < 0.85 else rng2.integers(2, 4)
                line_price = int(item_prices[ci]) * qty
                line_cost  = int(item_costs[ci])  * qty
                disc_amt   = int(line_price * discount_pct / 100)
                all_items.append({
                    "order_id":      oid,
                    "item_id":       item_ids[ci],
                    "quantity":      qty,
                    "unit_price":    int(item_prices[ci]),
                    "line_subtotal": line_price,
                    "discount_amt":  disc_amt,
                    "line_revenue":  line_price - disc_amt,
                    "line_cogs":     line_cost,
                })
                subtotal += (line_price - disc_amt)

            tax = int(subtotal * 0.08)
            total = subtotal + delivery_fee + tax

            pay = rng2.choice(PAY_METHODS, p=PAY_W)
            all_orders.append({
                "order_id":        oid,
                "restaurant_id":   rid,
                "customer_id":     cids[i],
                "order_datetime":  order_time,
                "order_date":      day_str,
                "order_hour":      int(hours[i]),
                "day_of_week":     dt.strftime("%A"),
                "channel":         ch,
                "order_type":      otype,
                "subtotal_vnd":    subtotal,
                "discount_pct":    discount_pct,
                "delivery_fee_vnd":delivery_fee,
                "tax_vnd":         tax,
                "total_vnd":       total,
                "payment_method":  pay,
                "n_items":         n_lines,
            })

orders = pd.DataFrame(all_orders)
order_items = pd.DataFrame(all_items)

orders.to_csv(f"{OUT}/orders.csv", index=False)
order_items.to_csv(f"{OUT}/order_items.csv", index=False)
print(f"✓ orders.csv       ({len(orders):,} rows)")
print(f"✓ order_items.csv  ({len(order_items):,} rows)")

# ─────────────────────────────────────────────
# 6. DAILY INVENTORY
# ─────────────────────────────────────────────
print("  Generating inventory …")

INGREDIENTS = [
    ("ING001","Beef Patty 120g",       "Protein",    "kg",   180000),
    ("ING002","Chicken Breast",        "Protein",    "kg",   120000),
    ("ING003","Chicken Wings",         "Protein",    "kg",   110000),
    ("ING004","Fish Fillet",           "Protein",    "kg",   150000),
    ("ING005","Pizza Dough Ball 250g", "Dough",      "unit",  12000),
    ("ING006","Burger Bun",            "Dough",      "unit",   4500),
    ("ING007","Mozzarella Cheese",     "Dairy",      "kg",   210000),
    ("ING008","Cheddar Cheese",        "Dairy",      "kg",   195000),
    ("ING009","Tomato Sauce",          "Sauce",      "litre",  28000),
    ("ING010","Mayonnaise",            "Sauce",      "kg",    45000),
    ("ING011","Ketchup",               "Sauce",      "kg",    35000),
    ("ING012","Potato (for fries)",    "Vegetable",  "kg",    18000),
    ("ING013","Lettuce",               "Vegetable",  "kg",    22000),
    ("ING014","Tomato",                "Vegetable",  "kg",    25000),
    ("ING015","Onion",                 "Vegetable",  "kg",    15000),
    ("ING016","Cooking Oil",           "Dry Goods",  "litre",  38000),
    ("ING017","Flour (All-purpose)",   "Dry Goods",  "kg",    18000),
    ("ING018","Coca-Cola Syrup",       "Beverage",   "litre",  55000),
    ("ING019","Pepperoni Slice",       "Protein",    "kg",   280000),
    ("ING020","Packaging (set)",       "Packaging",  "set",    8000),
]

inv_rows = []
rng3 = np.random.default_rng(21)
for _, r in restaurants.iterrows():
    rid = r["restaurant_id"]
    perf = r["perf_multiplier"]
    for dt in DATES:
        if pd.Timestamp(r["opening_date"]) > dt:
            continue
        mw = MONTH_W.get(dt.month, 1.0)
        dw = DAY_W[dt.dayofweek]
        for ing in INGREDIENTS:
            ing_id, ing_name, ing_cat, unit, unit_cost = ing
            par = round(30 * perf * mw, 1)           # par level (units)
            theoretical = round(par * dw * rng3.uniform(0.7, 1.0), 2)
            actual       = round(theoretical * rng3.uniform(0.88, 1.08), 2)  # ±12% variance
            waste        = round(max(0, actual - theoretical) + rng3.uniform(0, 0.5), 2)
            closing_stock= round(max(0, par - actual), 2)
            inv_rows.append({
                "date":           str(dt.date()),
                "restaurant_id":  rid,
                "ingredient_id":  ing_id,
                "ingredient_name":ing_name,
                "category":       ing_cat,
                "unit":           unit,
                "unit_cost_vnd":  unit_cost,
                "par_level":      par,
                "opening_stock":  round(closing_stock * rng3.uniform(0.9, 1.1), 2),
                "received_qty":   round(theoretical * rng3.uniform(0.9, 1.1), 2),
                "theoretical_usage": theoretical,
                "actual_usage":      actual,
                "waste_qty":         waste,
                "closing_stock":     closing_stock,
                "waste_cost_vnd":    round(waste * unit_cost, 0),
            })

inventory = pd.DataFrame(inv_rows)
inventory.to_csv(f"{OUT}/inventory_daily.csv", index=False)
print(f"✓ inventory_daily.csv ({len(inventory):,} rows)")

# ─────────────────────────────────────────────
# 7. DATE DIMENSION
# ─────────────────────────────────────────────
VN_HOLIDAYS_2024 = {
    "2024-01-01":"New Year's Day",       "2024-02-08":"Tet Holiday",
    "2024-02-09":"Tet Holiday",          "2024-02-10":"Tet Holiday",
    "2024-02-11":"Tet Holiday",          "2024-02-12":"Tet Holiday",
    "2024-02-13":"Tet Holiday",          "2024-04-18":"Hung Kings Festival",
    "2024-04-30":"Reunification Day",    "2024-05-01":"Labour Day",
    "2024-09-02":"National Day",
}
VN_HOLIDAYS_2025 = {
    "2025-01-01":"New Year's Day",       "2025-01-28":"Tet Holiday",
    "2025-01-29":"Tet Holiday",          "2025-01-30":"Tet Holiday",
    "2025-01-31":"Tet Holiday",          "2025-02-01":"Tet Holiday",
    "2025-02-02":"Tet Holiday",          "2025-04-07":"Hung Kings Festival",
    "2025-04-30":"Reunification Day",    "2025-05-01":"Labour Day",
    "2025-09-02":"National Day",
}
all_holidays = {**VN_HOLIDAYS_2024, **VN_HOLIDAYS_2025}

dim_date_rows = []
for dt in DATES:
    ds = str(dt.date())
    dim_date_rows.append({
        "date":          ds,
        "year":          dt.year,
        "quarter":       dt.quarter,
        "month":         dt.month,
        "month_name":    dt.strftime("%B"),
        "week_of_year":  dt.isocalendar()[1],
        "day_of_week":   dt.strftime("%A"),
        "day_of_month":  dt.day,
        "is_weekend":    dt.dayofweek >= 5,
        "is_holiday":    ds in all_holidays,
        "holiday_name":  all_holidays.get(ds, None),
        "fiscal_period": f"FY{dt.year}-Q{dt.quarter}",
    })

dim_date = pd.DataFrame(dim_date_rows)
dim_date.to_csv(f"{OUT}/dim_date.csv", index=False)
print(f"✓ dim_date.csv     ({len(dim_date)} rows)")

# ─────────────────────────────────────────────
# SUMMARY
# ─────────────────────────────────────────────
total_rev = orders["total_vnd"].sum()
print("\n" + "="*55)
print("  DATA GENERATION COMPLETE")
print("="*55)
print(f"  Restaurants   : {len(restaurants)}")
print(f"  Menu items    : {len(menu_items)}")
print(f"  Customers     : {len(customers):,}")
print(f"  Staff         : {len(staff)}")
print(f"  Orders        : {len(orders):,}")
print(f"  Order items   : {len(order_items):,}")
print(f"  Inventory rows: {len(inventory):,}")
print(f"  Simulated rev : {total_rev/1e9:.2f}B VND (~${total_rev/23000/1e6:.1f}M USD)")
print("="*55)
