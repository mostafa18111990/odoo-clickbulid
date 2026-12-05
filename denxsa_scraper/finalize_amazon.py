#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
تجهيز ملف أمازون النهائي من output/denxsa_amazon_126.csv:
عناوين إنجليزية + تصنيف feed_product_type + أعمدة الباركود + أعلام المراجعة.
الاستخدام:  python finalize_amazon.py
"""
import csv
import importlib.util
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("m", os.path.join(HERE, "scrape_denxsa.py"))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

# رمز المجموعة -> (feed_product_type, مسار الفئة المقترح في أمازون)
G = {
    "KIT": ("kitchen", "Home & Kitchen > Kitchen Appliances"),
    "HOME": ("home", "Home & Kitchen > Home Appliances / Cleaning"),
    "PC": ("personal_care_appliances", "Beauty & Health > Personal Care Appliances"),
    "TOOL": ("tools", "Tools & Home Improvement"),
    "AUTO": ("autoaccessory", "Automotive > Accessories"),
    "WIRE": ("wireless", "Electronics > Mobile Phone Accessories"),
    "CE": ("consumer_electronics", "Electronics"),
    "HP": ("headphones", "Electronics > Headphones"),
    "TOY": ("toys_and_games", "Video Games / Toys & Games"),
    "BUN": ("home", "BUNDLE - لا يُرفع كمنتج مفرد"),
}

# فهرس الصف في denxsa_amazon_126.csv -> (مجموعة, عنوان إنجليزي)
D = {
0: ("HOME", "Denx DX2923 Cordless Vacuum Cleaner, 100W, 2000mAh Rechargeable Battery, 2-in-1 Stick and Handheld, 400ml Dust Cup"),
1: ("KIT", "Denx DX4508 Home Slush and Ice Cream Machine, 2L, Built-in Cooling Compressor, 7 Programs, 185W, Touch Screen"),
2: ("KIT", "Denx DX3227 Portable Cordless Juice Blender, 600ml, Fast Type-C Charging"),
3: ("KIT", "Denx DX3228 Portable Cordless Juice Blender, 500ml, Fast Type-C Charging"),
4: ("KIT", "Denx DX3238 Dual Electric Citrus Juicer, 380ml, 100W"),
5: ("WIRE", "Denx DX441 Portable Power Bank, 30,000mAh, with Built-in Cables"),
6: ("WIRE", "Denx DX418 Portable Power Bank, Large Capacity 60,000mAh"),
7: ("WIRE", "Denx DX416 Portable Power Bank, 30,000mAh"),
8: ("WIRE", "Denx DX435 Solar Portable Power Bank, 30,000mAh"),
9: ("WIRE", "Denx DX436 Solar Power Bank, 50,000mAh"),
10: ("WIRE", "Denx Fast Desktop Charger, 320W, 8 Ports (4x Type-C + 4x USB-A)"),
11: ("WIRE", "Denx DX425 Power Bank, 10,000mAh, 38.5W Fast Charging with Wireless Charging"),
12: ("WIRE", "Denx DX433 High-Capacity Portable Charger, 20,000mAh"),
13: ("BUN", "Denx Bundle: Car Wash Pump + 40,000mAh Power Bank"),
14: ("BUN", "Denx Summer Deal 3 Bundle"),
15: ("BUN", "Denx Intimate Care Grooming Bundle"),
16: ("PC", "Denx Electric Nail File with LED Light, White"),
17: ("KIT", "Denx Ice Maker"),
18: ("BUN", "Denx Summer Deal 2 Bundle"),
19: ("BUN", "Denx Summer Deal 1 Bundle"),
20: ("HOME", "Denx DX3639 High-Precision Portable Digital Scale"),
21: ("KIT", "Denx DX3532 16-in-1 Cookie and Biscuit Press Gun"),
22: ("HOME", "Denx RA83 Portable Fan and Aroma Diffuser"),
23: ("HOME", "Denx DX2547 3D Moon Lamp"),
24: ("AUTO", "Denx DX3648 Illuminated Car Makeup Mirror"),
25: ("KIT", "Denx DX4401 Electric Bread and Toast Toaster, 2-Slot"),
26: ("TOY", "Denx X6 Portable Retro Game Console"),
27: ("PC", "Denx 3-in-1 Rechargeable Electric Cleaning Brush with 3 Interchangeable Heads"),
28: ("KIT", "Denx RA24 Electric Whisk and Mixer"),
29: ("KIT", "Denx DX2012 Hand Blender, 400W"),
30: ("WIRE", "Denx DX1286 Car Phone Holder, 360-Degree Rotation"),
31: ("WIRE", "Denx DX1269 Tablet and Phone Holder with 360-Degree Rotating Base"),
32: ("WIRE", "Denx DX1001 AUX Cable for iPhone"),
33: ("CE", "Denx GTS1360 Bluetooth Speaker"),
34: ("WIRE", "Denx DX1261 Magnetic Phone Stand with Wireless Charger"),
35: ("WIRE", "Denx DX506 240W USB-C Fast Charging Cable with LED Power Display, 1.2m"),
36: ("CE", "Denx Smart Watch"),
37: ("HOME", "Denx DX3629 High-Precision Digital Scale"),
38: ("PC", "Denx DX1357 Cordless Hair Comb, 3500W"),
39: ("WIRE", "Denx DX1262 Motorcycle Phone Holder"),
40: ("HP", "Denx DX652 Magnetic Bluetooth Headphones"),
41: ("PC", "Denx DX3705 Foot Smoothing Device"),
42: ("KIT", "Denx DX2040 Smart Portable USB Rechargeable Water Bottle Pump"),
43: ("CE", "Denx DX2515 Portable Bluetooth Thermal Label Printer"),
44: ("AUTO", "Denx DX128 Car Power Inverter"),
45: ("KIT", "Denx DX3641 Digital Food Scale Spoon"),
46: ("KIT", "Denx DX1721 Electric Citrus Juicer"),
47: ("PC", "Denx DX1787 Foot Massager and Foot Bath Device"),
48: ("CE", "Denx DX2591 Mini Portable Smart Projector, FHD 1080P"),
49: ("BUN", "Denx Savings Deal 7 Bundle"),
50: ("BUN", "Denx Savings Deal 6 Bundle"),
51: ("BUN", "Denx Savings Deal 5 Bundle"),
52: ("HP", "Denx Pro Bluetooth Headset"),
53: ("BUN", "Denx Daily Care Set"),
54: ("PC", "Denx DX3721 Electric Body Brush"),
55: ("BUN", "Denx Savings Deal 4 Bundle"),
56: ("CE", "Denx Projector"),
57: ("AUTO", "Denx DX3326 High-Pressure Car Wash Pump"),
58: ("BUN", "Denx Ramadan Cleaning Bundle"),
59: ("HOME", "Denx DX2062 Wet and Dry Vacuum Cleaner, 1500W"),
60: ("KIT", "Denx DX3223 Electric Dough Mixer"),
61: ("KIT", "Denx DX2050 Multi-Purpose Slicer"),
62: ("KIT", "Denx DX3621 Handheld Bag Sealer with 8 Adjustable Heat Levels, for Polypropylene and Polyethylene Plastic Bags and Food Packaging"),
63: ("KIT", "Denx DX3802 Electric Kettle"),
64: ("KIT", "Denx DX2092 Air Fryer, 2400W, 6L"),
65: ("KIT", "Denx DX2046 Electric Arabic Coffee Pot (Dallah), 800W, 1L"),
66: ("KIT", "Denx DX2007 Hand Blender, 7 Speeds, 260W"),
67: ("BUN", "Denx Economy Deal 3 Bundle"),
68: ("BUN", "Denx Economy Deal 2 Bundle"),
69: ("BUN", "Denx DX2902 Corded Vacuum Cleaner, 400W, 5m Cord + Smart Mop Bundle"),
70: ("HOME", "Denx DX2902 Corded Vacuum Cleaner, 400W, 5m Cord"),
71: ("KIT", "Multi-Function Blender and Grinder (third-party brand - review before listing)"),
72: ("CE", "Denx Smart Microphone (iPhone Lightning Connector)"),
73: ("BUN", "Denx Economy Deal Bundle"),
74: ("AUTO", "Denx DX3306 Car Polishing and Grinding Machine"),
75: ("TOOL", "Denx DX3232 Electric Drill"),
76: ("HOME", "Multi-Purpose Steam Cleaner"),
77: ("TOOL", "Denx DX1778 Complete Tool Kit: Drill and Multi-Purpose Hand Tools Set for Home and Office"),
78: ("AUTO", "Denx DX2532 Electric Air Pump"),
79: ("AUTO", "Denx DX1800 Cordless High-Pressure Car Pump"),
80: ("BUN", "Denx 3-Ton Car Kit Bundle: Electric Jack + Air Pump + Electric Tire Changer"),
81: ("KIT", "Denx DX2582 Rechargeable Turbo Jet Fan for Lighting Charcoal"),
82: ("BUN", "Denx Mega Deal 2 Bundle"),
83: ("HOME", "Denx DX1717 Electronic Scale"),
84: ("PC", "Denx DX1397 Body Hair Trimmer, Black"),
85: ("HOME", "Denx DX2541 Smart Bladeless Fan"),
86: ("HOME", "Denx DX2550 Aroma Diffuser"),
87: ("HOME", "Denx DX2534 Water Drop Air Humidifier"),
88: ("KIT", "Denx DX2015 Multi-Function Electric Kettle"),
89: ("WIRE", "Denx DX1284 Magnetic Car Phone Holder"),
90: ("KIT", "Denx DX2032 Pancake Maker"),
91: ("PC", "Denx DX1354 Automatic Ceramic Hair Curler for Curly Hair"),
92: ("KIT", "Denx DX1768 Portable Foldable Electric Kettle, 500W"),
93: ("KIT", "Denx DX1782 Vacuum Food Sealer with Heat Sealing for Bags"),
94: ("KIT", "Denx DX1774 Electric Water Kettle, 1.8L, 1500W"),
95: ("KIT", "Denx DX1770 Coffee Maker"),
96: ("KIT", "Denx DX1783 Fruit Blender, 1800W, 2L"),
97: ("CE", "Denx DX1794 Wired Keyboard and Mouse with LED Lighting"),
98: ("CE", "Denx DX2429 Wireless Karaoke Microphone with Bluetooth Speaker"),
99: ("HOME", "Denx DX1256 Multi-Purpose Desk Stand"),
100: ("PC", "Denx DX1345 Professional Hair Dryer, White and Black"),
101: ("PC", "Denx DX1349 Hair Dryer"),
102: ("PC", "Denx DX1346 Hair Curling Iron, 28mm, 60W"),
103: ("TOOL", "Denx DX2502 Cordless Screwdriver with Bit Set"),
104: ("KIT", "Denx DX2505 Coffee Bean and Spice Grinder"),
105: ("TOOL", "Denx DX2520 Cordless Wood Cutting Saw, 88V, 16cm, Dual Batteries"),
106: ("TOOL", "Denx DX1772 Rechargeable Screwdriver with Bit Set"),
107: ("PC", "Denx DX1350 Ceramic Hair Straightener"),
108: ("KIT", "Denx DX2010 Mini Portable Electric Juicer"),
109: ("KIT", "Denx DX2014 Glass Blender Jar"),
110: ("KIT", "Denx DX1760 Egg Boiler, 14 Eggs"),
111: ("KIT", "Denx DX2504 Spice Storage Container"),
112: ("KIT", "Denx DX1746 Meat and Vegetable Chopper, 3L"),
113: ("HOME", "Denx DX2511 U-Shaped Seat Cushion"),
114: ("KIT", "Denx DX2002 Steam Rice Cooker, 1L, 400W"),
115: ("KIT", "Denx DX2019 Rechargeable Electric Vegetable Corer"),
116: ("PC", "Denx DX2524 Water Flosser and Toothbrush"),
117: ("HOME", "Denx DX2523 Electric Air Blower for Dusting Home Furniture"),
118: ("KIT", "Denx DX2026 Potato Cutter"),
119: ("PC", "Denx DX1353 Hair Dryer and Styler"),
120: ("KIT", "Denx DX2001 Blender, 2800W"),
121: ("WIRE", "Denx DX417 Portable Charger, 40,000mAh, 66W"),
122: ("PC", "Denx Smart Electric Head Massager"),
123: ("KIT", "Denx DX2569 Electric Charcoal Grill Starter"),
124: ("HOME", "Denx DX2922 Cordless Vacuum Cleaner, 100W, 2000mAh Battery"),
125: ("CE", "Denx Smart Drink Holder with Speaker"),
}


def main():
    src = os.path.join(HERE, "output", "denxsa_amazon_126.csv")
    rows = list(csv.DictReader(open(src, encoding="utf-8-sig")))
    assert len(rows) == len(D) == 126
    for i, r in enumerate(rows):
        grp, title = D[i]
        r["item_name_en"] = title
        r["item_name"] = title[:200]
        r["feed_product_type"], r["amazon_category_suggestion"] = G[grp]
        flags = []
        if grp == "BUN":
            flags.append("حزمة عروض: تحتاج Bundle/Variation أو لا تُرفع")
        if i == 71:
            flags.append("ماركة طرف ثالث (Silver Crest) داخل منتج بعلامة Denx")
        if not r["bullet_point1"]:
            flags.append("بلا نقاط وصف")
        if r["stock_status"] != "In Stock":
            flags.append("غير متوفر")
        r["review_flag"] = " | ".join(flags)
        r["external_product_id"] = ""            # GTIN/EAN/UPC: غير متوفر على الموقع
        r["external_product_id_type"] = ""       # EAN أو GTIN أو UPC عند تعبئته
        for k in ("standard_price", "sale_price"):
            r[k] = float(r[k]) if r[k] else ""
        r["quantity"] = int(r["quantity"])
    # SKU: أمازون يتعامل مع الحالة بحساسية، نوحّدها ونحل التكرار بين DX2902 / dx2902
    for r in rows:
        r["item_sku"] = r["item_sku"].upper()
    rows[69]["item_sku"] = "DX2902-MOP"
    assert len({r["item_sku"] for r in rows}) == 126

    m.AMAZON_COLUMNS[:] = (
        ["feed_product_type", "item_sku", "external_product_id", "external_product_id_type",
         "item_name", "brand_name", "product_description"]
        + [f"bullet_point{i}" for i in range(1, 6)]
        + ["standard_price", "sale_price", "currency", "quantity", "main_image_url"]
        + [f"other_image_url{i}" for i in range(1, 5)]
    )
    m.EXTRA_COLUMNS[:] = ["review_flag", "amazon_category_suggestion", "description_status",
                          "item_name_ar", "item_name_en", "category", "subcategory",
                          "product_url", "stock_status", "image_warning"]
    m.save(rows, os.path.join(HERE, "output", "denxsa_amazon_final"))
    print("saved", len(rows))


if __name__ == "__main__":
    main()
