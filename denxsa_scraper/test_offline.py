"""اختبار محلي للمحلل على صفحة منتج تجريبية بشكل Salla (ليست من الموقع الحقيقي)."""
import json, scrape_denxsa as s

ld = {"@type": "Product", "name": "مكنسة   كهربائية <b>Denx</b>", "sku": "DX-100",
      "description": "<ul><li>قوة شفط عالية ٢٠٠٠ واط</li><li>خزان 3 لتر</li></ul>",
      "image": ["https://cdn.salla.sa/abc/x.jpg?w=100", "https://cdn.salla.sa/abc/y.png"],
      "offers": {"price": "٢٤٩.٠٠", "availability": "https://schema.org/InStock"}}
bc = {"@type": "BreadcrumbList", "itemListElement": [
    {"position": 1, "name": "الرئيسية"}, {"position": 2, "name": "أجهزة منزلية"},
    {"position": 3, "name": "مكانس"}]}
page = f"""<html><body><script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
<script type="application/ld+json">{json.dumps(bc, ensure_ascii=False)}</script>
<div class="before-price">٣٠٠ ر.س</div></body></html>"""
p = s.parse_product(page, "https://denxsa.com/x/p123")
row = s.to_amazon_row(p, "", 10)
assert row["standard_price"] == 300 and row["sale_price"] == 249, row
assert row["main_image_url"] == "https://cdn.salla.sa/abc/x.jpg"
assert row["bullet_point2"] == "خزان 3 لتر" and row["category"] == "أجهزة منزلية"
s.save([row], "/tmp/claude-0/s/026372776207/scratchpad/t")
print("OK", row["item_name"], row["quantity"])
