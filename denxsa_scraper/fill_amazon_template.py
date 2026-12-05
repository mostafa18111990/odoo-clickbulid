#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
تعبئة قالب أمازون الجديد (Amazon.sa - Product Types) بالمنتجات المطابقة لأنواعه:
FOOD_BLENDER / ICE_CREAM_MAKER / CLEANING_BRUSH.

الاستخدام:
    python fill_amazon_template.py <قالب.xlsm> <الخرج.xlsm>
المصدر: output/denxsa_amazon_final.csv (الصفوف مختارة بالـ SKU).
القيم الإنجليزية مكتوبة من معلومات صفحة المنتج في denxsa.com فقط، دون إضافة مواصفات.
"""
import csv
import os
import re
import sys

import openpyxl

HERE = os.path.dirname(os.path.abspath(__file__))
MP = "[marketplace_id=A17E79C6D8DWNP]"
LANG = "[language_tag=en_AE]"

NODE = {  # القيم كما تظهر في القائمة المنسدلة للقالب
    "FOOD_BLENDER_HAND": "المنزل والمطبخ > الأجهزة المنزلية > أجهزة صغيرة > الخلاطات ومحضرات الطعام > الخلاطات المنزلية > الخلاطات اليدوية (16888965031)",
    "FOOD_BLENDER_PERSONAL": "المنزل والمطبخ > الأجهزة المنزلية > أجهزة صغيرة > الخلاطات ومحضرات الطعام > الخلاطات المنزلية > خلاطات الحجم الشخصي (16888966031)",
    "FOOD_BLENDER_TOP": "المنزل والمطبخ > الأجهزة المنزلية > أجهزة صغيرة > الخلاطات ومحضرات الطعام > الخلاطات المنزلية > خلاطات على الاسطح (16888964031)",
    "ICE": "المنزل والمطبخ > الأجهزة المنزلية > أجهزة صغيرة > أجهزة المطبخ المتخصصة > صانعات البوظة (16856860031)",
    "BRUSH": "المنزل والمطبخ > أدوات التنظيف المنزلية والمكانس الكهربائية > فراشي التنظيف (16856204031)",
}

# SKU -> بيانات إنجليزية (من صفحة المنتج فقط)
P = {
    "DX3227": dict(
        type="FOOD_BLENDER", node="FOOD_BLENDER_PERSONAL", model="DX3227", style="Mini Blenders",
        name="Denx DX3227 Portable Cordless Juice Blender, 600ml, 50W Motor, USB Type-C Fast Charging",
        desc="The Denx DX3227 portable blender lets you prepare fresh juices and smoothies anywhere. It has a 600ml capacity and a cordless design, so you do not need a power outlet, making it handy for the gym, trips or work. A 50W motor blends fruit and soft smoothies, and it supports fast charging through a Type-C port. A side handle makes it easy to carry, and the lightweight body is easy to clean.",
        bullets=["600ML CAPACITY: Prepare a larger serving of your favorite juices and smoothies on the go.",
                 "CORDLESS DESIGN: Fully portable, with no cables or power outlets needed while blending.",
                 "50W MOTOR: Efficient motor for blending fruit and soft smoothies.",
                 "TYPE-C FAST CHARGING: Recharge quickly through a Type-C port.",
                 "EASY TO CARRY AND CLEAN: Side carrying handle and a lightweight body that is easy to clean."],
        keywords="portable blender; cordless blender; juice blender; smoothie blender; rechargeable blender",
        cap=(600, "Milliliters"), watt=50, power="Battery Powered", feats=["Cordless", "Portable", "USB Rechargeable"],
        uses=["Blending", "Juices"], batt=("Yes", "Yes"), dg=None),
    "DX3228": dict(
        type="FOOD_BLENDER", node="FOOD_BLENDER_PERSONAL", model="DX3228", style="Mini Blenders",
        name="Denx DX3228 Portable Cordless Juice Blender, 500ml, 60W Motor, Digital Battery Display, USB Type-C Fast Charging",
        desc="The Denx DX3228 cordless portable blender lets you enjoy fresh juice anywhere: at the gym, at work or on trips. It has no cord, so there is no need to look for an outlet. A smart digital display shows the battery charge level, and it supports fast charging through a Type-C port that works with most phone chargers. A 60W motor turns fresh fruit into a smooth smoothie in seconds, and the 500ml size is easy to carry in a bag.",
        bullets=["CORDLESS FREEDOM: Wireless design with one-touch operation, so you can blend wherever you are.",
                 "DIGITAL BATTERY DISPLAY: A smart display shows the exact battery charge level.",
                 "TYPE-C FAST CHARGING: Compatible with most current phone chargers.",
                 "60W MOTOR: Turns fresh fruit into a smooth smoothie in seconds.",
                 "500ML SIZE: A convenient size that is easy to carry in a bag."],
        keywords="portable blender; cordless blender; juice blender; smoothie blender; rechargeable blender",
        cap=(500, "Milliliters"), watt=60, power="Battery Powered", feats=["Cordless", "Portable", "USB Rechargeable"],
        uses=["Blending", "Juices"], batt=("Yes", "Yes"), dg=None),
    "DX2012": dict(
        type="FOOD_BLENDER", node="FOOD_BLENDER_HAND", model="DX2012", style="Immersion Blenders",
        name="Denx DX2012 Hand Blender, 400W, Stainless Steel Dual Blade, 1.3m Cord",
        desc="The Denx DX2012 hand blender has a durable, practical design that is easy to use and maintain. Dual blades made of 304 stainless steel mix ingredients effectively, whether vegetables, fruit or other ingredients, and the high speed saves time and effort. Use it to blend fresh juices, soups and sauces, mix dry and liquid ingredients for dough and cake batter, or whip eggs and cream. Specifications: 230V, 400W, British standard plug, 1.3m cable, size 38 x 6.3 cm, weight 440 g, stainless steel body.",
        bullets=["400W MOTOR: High-speed blending that saves time and effort when preparing food.",
                 "304 STAINLESS STEEL DUAL BLADE: Blends vegetables, fruit and other ingredients effectively.",
                 "STAINLESS STEEL BODY: Durable and practical design that is easy to use and maintain.",
                 "VERSATILE: Blend juices, soups and sauces, mix dough and cake batter, and whip eggs and cream.",
                 "1.3M CABLE: A long cable for flexible use. Weight 440 g, size 38 x 6.3 cm."],
        keywords="hand blender; immersion blender; stick blender; stainless steel blender; 400w blender",
        watt=400, power="Corded Electric", blade="Stainless Steel", material="Stainless Steel", weight=(440, "Grams"),
        voltage=230, plug="Type G", cord=(1.3, "Meters"), dims=(38, 6.3), uses=["Blending", "Mixing", "Whipping"],
        batt=("No", "No"), dg="Not Applicable"),
    "DX1783": dict(
        type="FOOD_BLENDER", node="FOOD_BLENDER_TOP", model="DX1783", style="Countertop Blenders",
        name="Denx DX1783 Countertop Blender, 2L BPA-Free Tritan Jar, 10 Speeds, Ice Crushing",
        desc="The Denx DX1783 high-speed countertop blender has a powerful motor and a large 2L jar made of BPA-free Tritan. Use it to make ice cream, smoothies and shakes, mixed drinks and salsa, and to crush ice, grind and blend. It has 10 speeds and is dishwasher safe. The blender only runs when the jar and lid are in place and has overheat protection. Package includes: 1 x blender and 1 x instruction manual.",
        bullets=["POWERFUL MOTOR: High-speed blending for smoothies, shakes, ice cream and mixed drinks.",
                 "2L LARGE JAR: Made of BPA-free Tritan.",
                 "10 SPEEDS: Control the texture for crushing ice, grinding and blending.",
                 "SAFETY PROTECTION: Only runs when the jar and lid are in place, with overheat protection.",
                 "DISHWASHER SAFE: Package includes 1 blender and 1 instruction manual."],
        keywords="countertop blender; smoothie blender; ice crushing blender; 2 liter blender; high speed blender",
        cap=(2, "Liters"), power="Corded Electric", material="Plastic", speeds=10, dishwasher="Yes",
        feats=["Multiple Speeds", "Safety Lock", "Thermal Protection System"], uses=["Blending", "Ice Crush", "Juices"],
        comps=["Instruction Manual"], pkg_weight=(4.5, "Kilograms"), free=["BPA Free"], batt=("No", "No"), dg="Not Applicable"),
    "DX2001": dict(
        type="FOOD_BLENDER", node="FOOD_BLENDER_TOP", model="DX2001", style="Countertop Blenders",
        name="Denx DX2001 Countertop Blender, 1.5L Large Jar, Stainless Steel Body",
        desc="The Denx DX2001 blender has a stainless steel outer body and a large 1.5 liter jar. Model number DX2001, rated voltage 220V, product size 38 x 13.8 cm.",
        bullets=["MODEL DX2001: Countertop blender from Denx.",
                 "1.5L LARGE JAR: A big jar for preparing larger servings.",
                 "STAINLESS STEEL OUTER BODY: Durable exterior housing.",
                 "220V RATED VOLTAGE.",
                 "PRODUCT SIZE: 38 x 13.8 cm."],
        keywords="countertop blender; kitchen blender; 1.5 liter blender; stainless steel blender",
        cap=(1.5, "Liters"), power="Corded Electric", material="Stainless Steel", voltage=220, dims=(38, 13.8),
        batt=("No", "No"), dg="Not Applicable"),
    "DX4508": dict(
        type="ICE_CREAM_MAKER", node="ICE", model="DX4508", style=None,
        name="Denx DX4508 Home Slush and Ice Cream Machine, 2L, Built-in Cooling Compressor, 7 Programs, 185W, Touch Screen",
        desc="Make slush, ice cream and iced drinks at home with the Denx DX4508. Its built-in cooling compressor gives professional results without freezing the bowl in advance. It has a 2 liter capacity, 7 smart programs and an easy-to-use touch screen, and you can adjust the freezing level and texture. Prepare slush, milkshakes, frozen juices and soft ice cream. Parts are easy to remove and clean. Specifications: model DX4508, capacity 2L, power 185W, voltage 220-240V, frequency 50-60Hz, refrigerant R290 (40 g), touch control, 7 programs.",
        bullets=["BUILT-IN COOLING COMPRESSOR: Professional results without pre-freezing the bowl.",
                 "2L LARGE CAPACITY: Prepare slush, ice cream, milkshakes and frozen juices at home.",
                 "7 SMART PROGRAMS: Easy-to-use touch screen for different drinks and frozen desserts.",
                 "ADJUSTABLE FREEZING: Control the freezing level and texture to your preference.",
                 "185W POWER: Removable parts that are easy to clean."],
        keywords="ice cream maker; slush machine; milkshake machine; frozen drinks machine; home ice cream machine",
        cap=(2, "Liters"), watt=185, power="Corded Electric", feats=["Built-In Compressor"], dessert="Ice Cream",
        uses=["Residential"], control="Touch", batt=("No", "No"), dg="Not Applicable"),
    "BRUSH": dict(
        type="CLEANING_BRUSH", node="BRUSH", model="BRUSH", style=None,
        name="Denx 3-in-1 Rechargeable Electric Cleaning Brush with 3 Interchangeable Heads, 360-Degree Rotation, USB Charging",
        desc="The Denx 3-in-1 electric cleaning brush makes cleaning and polishing around the home faster and easier. Its 360-degree rotation and a motor of up to 17,000 RPM help remove stubborn dirt and grease. It comes with three interchangeable heads: a hard plastic bristle head for rough surfaces, tiles, ceramic and sinks, a soft sponge head for delicate or scratch-prone items such as cookware and mirrors, and a cotton polishing pad for ceramic, tiles, furniture and glass. Cordless operation with a USB rechargeable battery gives 4 to 5 hours of use after a 3-hour charge. Size 20 x 11.8 x 7 cm, weight 372.5 g, moisture-resistant plastic. Box contents: the electric cleaning brush, 3 cleaning and polishing heads, a plastic wall hanger and a USB charging cable.",
        bullets=["3 INTERCHANGEABLE HEADS: Hard plastic bristles, a soft sponge and a cotton polishing pad.",
                 "360-DEGREE ROTATION: Motor of up to 17,000 RPM removes stubborn dirt and grease.",
                 "CORDLESS: USB rechargeable battery gives 4 to 5 hours of use after a 3-hour charge.",
                 "COMFORTABLE DESIGN: Lightweight at 372.5 g, with a plastic wall hanger for storage.",
                 "WHAT IS IN THE BOX: Brush, 3 heads, wall hanger and USB charging cable."],
        keywords="electric cleaning brush; rechargeable cleaning brush; scrub brush; cordless cleaning brush; 3 in 1 brush",
        material="Plastic", feats=["Rechargeable", "Replaceable Head", "Lightweight"], comps=["Attachment", "Holder", "Charger"],
        weight=(372.5, "Grams"), brush_dims=(20, 11.8), batt=("Yes", "Yes"), dg=None,
        brush_use="Cleaning", motorized="Yes", bristle="Other"),
}

SKUS = ["DX3227", "DX3228", "DX2012", "DX1783", "DX2001", "DX4508", "BRUSH"]


def main(src, dst):
    rows = {r["item_sku"].upper(): r for r in csv.DictReader(
        open(os.path.join(HERE, "output", "denxsa_amazon_final.csv"), encoding="utf-8-sig"))}
    wb = openpyxl.load_workbook(src, keep_vba=True)
    ws = wb["Template"]

    # فهرس الأعمدة: (اسم الخاصية بعد إزالة marketplace/language) -> رقم العمود
    col = {}
    for c in range(1, ws.max_column + 1):
        k = ws.cell(5, c).value
        if k:
            col[k.replace(MP, "").replace(LANG, "")] = c

    def put(r, key, val):
        if val is None or val == "":
            return
        if key not in col:
            raise KeyError(key)
        ws.cell(r, col[key], val)

    notes = []
    r = 7
    for sku in SKUS:
        s, d = rows[sku], P[sku]
        flags = []
        put(r, "contribution_sku#1.value", sku)
        put(r, "product_type#1.value", d["type"])
        put(r, "::record_action", "Create or Replace (Full Update)")
        put(r, "item_name#1.value", d["name"])
        put(r, "brand#1.value", "Denx")
        put(r, "amzn1.volt.ca.product_id_type", "GTIN Exempt")
        put(r, "recommended_browse_nodes#1.value", NODE[d["node"]])
        if d["model"] != "BRUSH":
            put(r, "model_number#1.value", d["model"])
            put(r, "model_name#1.value", d["model"])
        # الصور: JPG أولاً (أمازون يقبل JPEG/TIFF/GIF حسب ورقة Images)
        imgs = [s["main_image_url"]] + [s[f"other_image_url{i}"] for i in range(1, 5) if s[f"other_image_url{i}"]]
        imgs = sorted(imgs, key=lambda u: not u.lower().endswith(".jpg"))
        if not imgs[0].lower().endswith(".jpg"):
            flags.append("لا توجد صورة JPG: الصورة الرئيسية PNG وقد ترفضها أمازون")
        put(r, "main_product_image_locator#1.media_location", imgs[0])
        for i, u in enumerate(imgs[1:6], 1):
            put(r, f"other_product_image_locator_{i}#1.media_location", u)
        put(r, "product_description#1.value", d["desc"])
        for i, b in enumerate(d["bullets"], 1):
            put(r, f"bullet_point#{i}.value", b)
        put(r, "generic_keyword#1.value", d["keywords"])
        put(r, "style#1.value", d.get("style"))
        put(r, "number_of_items#1.value", 1)
        put(r, "item_package_quantity#1.value", 1)
        if d.get("material"):
            put(r, "material#1.value", d["material"])
        for i, f in enumerate(d.get("feats", []), 1):
            put(r, f"special_feature#{i}.value", f)
        if d.get("cap"):
            put(r, "capacity#1.value", d["cap"][0]); put(r, "capacity#1.unit", d["cap"][1])
        if d.get("watt"):
            put(r, "wattage#1.value", d["watt"]); put(r, "wattage#1.unit", "Watts")
        if d.get("power"):
            put(r, "power_source_type#1.value", d["power"])
        if d.get("blade"):
            put(r, "blade#1.material#1.value", d["blade"])
        if d.get("speeds"):
            put(r, "number_of_speeds#1.value", d["speeds"])
        if d.get("dishwasher"):
            put(r, "is_dishwasher_safe#1.value", d["dishwasher"])
        for i, u in enumerate(d.get("uses", []), 1):
            put(r, f"recommended_uses_for_product#{i}.value", u)
        for i, c_ in enumerate(d.get("comps", []), 1):
            put(r, f"included_components#{i}.value", c_)
        for i, f in enumerate(d.get("free", []), 1):
            put(r, f"material_type_free#{i}.value", f)
        if d.get("voltage"):
            put(r, "voltage#1.value", d["voltage"]); put(r, "voltage#1.unit", "Volts")
        if d.get("plug"):
            put(r, "power_plug_type#1.value", d["plug"])
        if d.get("cord"):
            put(r, "control_cord#1.length#1.value", d["cord"][0]); put(r, "control_cord#1.length#1.unit", d["cord"][1])
        if d.get("weight"):
            put(r, "item_weight#1.value", d["weight"][0]); put(r, "item_weight#1.unit", d["weight"][1])
        if d.get("pkg_weight"):
            put(r, "item_package_weight#1.value", d["pkg_weight"][0]); put(r, "item_package_weight#1.unit", d["pkg_weight"][1])
        if d.get("dims"):
            put(r, "item_length_width_height#1.length.value", d["dims"][0]); put(r, "item_length_width_height#1.length.unit", "Centimeters")
            put(r, "item_length_width_height#1.width.value", d["dims"][1]); put(r, "item_length_width_height#1.width.unit", "Centimeters")
        if d.get("brush_dims"):
            put(r, "item_length#1.value", d["brush_dims"][0]); put(r, "item_length#1.unit", "Centimeters")
            put(r, "item_width#1.value", d["brush_dims"][1]); put(r, "item_width#1.unit", "Centimeters")
        if d.get("dessert"):
            put(r, "frozen_dessert_type#1.value", d["dessert"])
        if d.get("control"):
            put(r, "control_method#1.value", d["control"])
        if d.get("brush_use"):
            put(r, "compliance_brush_intended_use#1.value", d["brush_use"])
            put(r, "compliance_is_motorized#1.value", d["motorized"])
            put(r, "compliance_bristle_material#1.value", d["bristle"])
        # العرض
        price = float(s["sale_price"] or s["standard_price"])
        put(r, "condition_type#1.value", "New")
        put(r, "list_price#1.currency", "SAR")
        put(r, "list_price#1.value_with_tax", float(s["standard_price"]))
        put(r, "fulfillment_availability#1.fulfillment_channel_code", "Fulfilment by Merchant (Default)")
        put(r, "fulfillment_availability#1.quantity", int(s["quantity"]))
        put(r, "purchasable_offer[audience=ALL]#1.our_price#1.schedule#1.value_with_tax", price)
        # الامتثال
        put(r, "batteries_required#1.value", d["batt"][0])
        put(r, "batteries_included#1.value", d["batt"][1])
        if d.get("dg"):
            put(r, "supplier_declared_dg_hz_regulation#1.value", d["dg"])
        else:
            flags.append("بطارية: أكمل نوع البطارية وبيانات الليثيوم وDangerous Goods")
        flags.append("Country of Origin فارغ (إلزامي)")
        notes.append((sku, d["name"], price, "; ".join(flags)))
        r += 1

    wb.save(dst)
    with open(os.path.splitext(dst)[0] + "_notes.csv", "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["sku", "item_name", "your_price_sar", "to_complete"])
        w.writerows(notes)
    print("filled", len(notes), "rows ->", dst)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
