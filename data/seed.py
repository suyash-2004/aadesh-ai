"""Synthetic seed data (Phase 2, step 1). Deterministic: same output every run.

uv run python data/seed.py              # writes data/fixtures.json
uv run python data/seed.py --firestore  # also loads it into Firestore (GOOGLE_CLOUD_PROJECT from .env)

All data is invented. Brand names are used only so speech sounds realistic; prices and stock are fake.
"""
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

OUT = Path(__file__).parent / "fixtures.json"
rng = random.Random(42)

# code, brand, name, category, aliases (latin spoken forms + mishearings, Devanagari, Tamil),
# packs: (pack_size, units_per_box, boxes_per_carton, mrp_per_unit)
CATALOGUE = [
    ("PARLEG", "Parle", "Parle-G", "biscuits", ["parle g", "parle ji", "parley g", "parleg", "पारले जी", "பார்லே ஜி"],
     [("70g", 12, 24, 10), ("250g", 6, 12, 30), ("800g", 4, 6, 90)]),
    ("MONACO", "Parle", "Monaco", "biscuits", ["monaco", "monako", "मोनाको", "மொனாக்கோ"],
     [("75g", 12, 24, 10), ("200g", 6, 12, 30)]),
    ("GOODDAY", "Britannia", "Good Day", "biscuits", ["good day", "gud day", "गुड डे", "குட் டே"],
     [("60g", 12, 24, 10), ("200g", 6, 12, 35), ("600g", 4, 6, 100)]),
    ("MARIE", "Britannia", "Marie Gold", "biscuits", ["marie gold", "mari gold", "मैरी गोल्ड", "மேரி கோல்ட்"],
     [("120g", 12, 12, 20), ("250g", 6, 12, 40)]),
    ("BOURBON", "Britannia", "Bourbon", "biscuits", ["bourbon", "borbon", "बोरबॉन", "போர்பன்"],
     [("60g", 12, 24, 10), ("150g", 6, 12, 30)]),
    ("DARKFAN", "Sunfeast", "Dark Fantasy", "biscuits", ["dark fantasy", "dark fantacy", "डार्क फैंटसी", "டார்க் ஃபேண்டஸி"],
     [("75g", 12, 12, 40), ("300g", 6, 6, 150)]),
    ("HIDESEEK", "Parle", "Hide & Seek", "biscuits", ["hide and seek", "hide n seek", "हाइड एंड सीक", "ஹைட் அண்ட் சீக்"],
     [("100g", 12, 12, 30), ("200g", 6, 12, 60)]),
    ("KRACKJACK", "Parle", "Krackjack", "biscuits", ["krackjack", "crack jack", "क्रैकजैक", "கிராக்ஜாக்"],
     [("60g", 12, 24, 10), ("200g", 6, 12, 35)]),
    ("MAGGI", "Nestle", "Maggi Masala Noodles", "noodles", ["maggi", "megi", "maagi", "magi", "मैगी", "மேகி"],
     [("70g", 12, 12, 14), ("140g", 6, 12, 28), ("280g", 6, 6, 56)]),
    ("YIPPEE", "Sunfeast", "Yippee Noodles", "noodles", ["yippee", "yipee", "yippie", "यिप्पी", "யிப்பி"],
     [("70g", 12, 12, 14), ("240g", 6, 6, 50)]),
    ("TOPRAMEN", "Nissin", "Top Ramen", "noodles", ["top ramen", "top raman", "टॉप रेमन", "டாப் ரேமன்"],
     [("70g", 12, 12, 15), ("280g", 6, 6, 58)]),
    ("CHINGS", "Ching's", "Ching's Hakka Noodles", "noodles", ["chings", "ching hakka", "चिंग्स", "சிங்ஸ்"],
     [("150g", 12, 6, 40)]),
    ("SURFEXCEL", "Surf Excel", "Surf Excel Easy Wash", "detergent",
     ["surf excel", "surf", "sarf", "surf exel", "सर्फ एक्सेल", "सर्फ", "சர்ஃப் எக்செல்"],
     [("500g", 12, 4, 70), ("1kg", 6, 4, 140), ("4kg", 2, 4, 540)]),
    ("ARIEL", "Ariel", "Ariel Matic", "detergent", ["ariel", "aerial", "एरियल", "ஏரியல்"],
     [("500g", 12, 4, 75), ("1kg", 6, 4, 150), ("2kg", 4, 4, 290)]),
    ("TIDE", "Tide", "Tide Plus", "detergent", ["tide", "taid", "टाइड", "டைட்"],
     [("500g", 12, 4, 60), ("1kg", 6, 4, 115)]),
    ("RIN", "Rin", "Rin Detergent Powder", "detergent", ["rin", "reen", "रिन", "ரின்"],
     [("500g", 12, 4, 45), ("1kg", 6, 4, 88)]),
    ("WHEEL", "Wheel", "Wheel Active", "detergent", ["wheel", "weel", "व्हील", "வீல்"],
     [("500g", 12, 4, 30), ("1kg", 6, 4, 58), ("2kg", 4, 4, 112)]),
    ("VIM", "Vim", "Vim Dishwash Bar", "detergent", ["vim", "vim bar", "veem", "विम", "விம்"],
     [("155g", 24, 4, 12), ("300g", 12, 4, 25), ("500g", 12, 2, 40)]),
    ("DOVE", "Dove", "Dove Cream Bar", "soap", ["dove", "dav", "डव", "டவ்"],
     [("100g", 12, 12, 60), ("3x100g", 6, 6, 170)]),
    ("LUX", "Lux", "Lux Soap", "soap", ["lux", "lucks", "लक्स", "லக்ஸ்"],
     [("100g", 12, 12, 35), ("4x100g", 6, 6, 135)]),
    ("LIFEBUOY", "Lifebuoy", "Lifebuoy Soap", "soap", ["lifebuoy", "lifeboy", "life boy", "लाइफबॉय", "லைஃப்பாய்"],
     [("100g", 12, 12, 30), ("4x100g", 6, 6, 115)]),
    ("DETTOL", "Dettol", "Dettol Soap", "soap", ["dettol", "detol", "डेटॉल", "டெட்டால்"],
     [("75g", 12, 12, 40), ("125g", 12, 6, 62)]),
    ("SANTOOR", "Santoor", "Santoor Soap", "soap", ["santoor", "santur", "संतूर", "சந்தூர்"],
     [("100g", 12, 12, 34), ("4x100g", 6, 6, 130)]),
    ("CINTHOL", "Cinthol", "Cinthol Soap", "soap", ["cinthol", "sinthol", "सिंथॉल", "சிந்தால்"],
     [("100g", 12, 12, 36)]),
    ("COLGATE", "Colgate", "Colgate Strong Teeth", "toothpaste",
     ["colgate", "kolgate", "colget", "कोलगेट", "கோல்கேட்"],
     [("100g", 12, 6, 55), ("200g", 6, 6, 105), ("300g", 6, 4, 150)]),
    ("CLOSEUP", "Closeup", "Closeup Toothpaste", "toothpaste", ["closeup", "close up", "क्लोज़अप", "க்ளோசப்"],
     [("80g", 12, 6, 50), ("150g", 6, 6, 92)]),
    ("PEPSODENT", "Pepsodent", "Pepsodent Toothpaste", "toothpaste", ["pepsodent", "pepsodant", "पेप्सोडेंट", "பெப்சோடென்ட்"],
     [("100g", 12, 6, 45), ("200g", 6, 6, 85)]),
    ("DABURRED", "Dabur", "Dabur Red Paste", "toothpaste", ["dabur red", "dabar red", "डाबर रेड", "டாபர் ரெட்"],
     [("100g", 12, 6, 52), ("200g", 6, 6, 98)]),
    ("REDLABEL", "Brooke Bond", "Brooke Bond Red Label", "tea",
     ["red label", "red lable", "brooke bond", "रेड लेबल", "ரெட் லேபிள்"],
     [("250g", 12, 4, 130), ("500g", 6, 4, 255), ("1kg", 6, 2, 500)]),
    ("TATATEA", "Tata", "Tata Tea Premium", "tea", ["tata tea", "tata chai", "टाटा टी", "டாடா டீ"],
     [("250g", 12, 4, 125), ("500g", 6, 4, 245), ("1kg", 6, 2, 480)]),
    ("TAJMAHAL", "Brooke Bond", "Taj Mahal Tea", "tea", ["taj mahal", "taj", "ताज महल", "தாஜ் மஹால்", "taj mahal tea thool"],
     [("250g", 12, 4, 170), ("500g", 6, 4, 335)]),
    ("WAGHBAKRI", "Wagh Bakri", "Wagh Bakri Tea", "tea", ["wagh bakri", "bagh bakri", "वाघ बकरी", "வாக் பக்ரி"],
     [("250g", 12, 4, 140), ("500g", 6, 4, 275)]),
    ("THUMSUP", "Coca-Cola", "Thums Up", "drinks", ["thums up", "thumbs up", "thumsup", "थम्स अप", "தம்ஸ் அப்"],
     [("250ml", 24, 1, 20), ("750ml", 12, 1, 40), ("2l", 6, 1, 95)]),
    ("FROOTI", "Parle Agro", "Frooti", "drinks", ["frooti", "fruity", "फ्रूटी", "ஃப்ரூட்டி"],
     [("125ml", 30, 1, 10), ("600ml", 12, 1, 35)]),
    ("MAAZA", "Coca-Cola", "Maaza", "drinks", ["maaza", "maza", "माज़ा", "மாசா"],
     [("250ml", 24, 1, 20), ("600ml", 12, 1, 38), ("1.2l", 6, 1, 70)]),
    ("SPRITE", "Coca-Cola", "Sprite", "drinks", ["sprite", "spright", "स्प्राइट", "ஸ்ப்ரைட்"],
     [("250ml", 24, 1, 20), ("750ml", 12, 1, 40), ("2l", 6, 1, 95)]),
    ("PEPSI", "PepsiCo", "Pepsi", "drinks", ["pepsi", "पेप्सी", "பெப்சி"],
     [("250ml", 24, 1, 20), ("750ml", 12, 1, 40), ("2l", 6, 1, 95)]),
    ("LIMCA", "Coca-Cola", "Limca", "drinks", ["limca", "limka", "लिम्का", "லிம்கா"],
     [("250ml", 24, 1, 20), ("750ml", 12, 1, 40)]),
    ("SENSODYNE", "Sensodyne", "Sensodyne Toothpaste", "toothpaste", ["sensodyne", "sensodine", "सेंसोडाइन", "சென்சோடைன்"],
     [("70g", 12, 6, 120), ("150g", 6, 6, 240)]),
    ("UNCLECHIPPS", "Uncle Chipps", "Uncle Chipps Spicy Treat", "snacks", ["uncle chipps", "uncle chips", "अंकल चिप्स", "அங்கிள் சிப்ஸ்"],
     [("27g", 24, 4, 10), ("55g", 12, 4, 20)]),
    ("LAYS", "Lay's", "Lay's Magic Masala", "snacks", ["lays", "lay's", "les", "लेज़", "லேஸ்"],
     [("26g", 24, 4, 10), ("52g", 12, 4, 20), ("90g", 12, 4, 40)]),
    ("KURKURE", "Kurkure", "Kurkure Masala Munch", "snacks", ["kurkure", "kurkuri", "कुरकुरे", "குர்குரே"],
     [("40g", 24, 4, 10), ("90g", 12, 4, 20)]),
    ("BINGO", "Bingo", "Bingo Mad Angles", "snacks", ["bingo", "mad angles", "बिंगो", "பிங்கோ"],
     [("36g", 24, 4, 10), ("72g", 12, 4, 20)]),
    ("HALDIRAM", "Haldiram's", "Haldiram's Aloo Bhujia", "snacks", ["haldiram", "bhujia", "हल्दीराम", "ஹல்திராம்"],
     [("200g", 12, 4, 55), ("400g", 6, 4, 105)]),
    ("FORTUNE", "Fortune", "Fortune Sunflower Oil", "oil", ["fortune", "fortune oil", "फॉर्च्यून", "ஃபார்ச்சூன்"],
     [("1l", 12, 1, 150), ("5l", 2, 1, 720)]),
    ("SAFFOLA", "Saffola", "Saffola Gold Oil", "oil", ["saffola", "safola", "सफोला", "சஃபோலா", "saffola ennai"],
     [("1l", 12, 1, 190), ("5l", 2, 1, 900)]),
    ("DHARA", "Dhara", "Dhara Mustard Oil", "oil", ["dhara", "dhaara", "sarson tel", "धारा", "தாரா", "kadugu ennai"],
     [("1l", 12, 1, 165), ("5l", 2, 1, 790)]),
    ("SUNDROP", "Sundrop", "Sundrop Heart Oil", "oil", ["sundrop", "sun drop", "सनड्रॉप", "சன்ட்ராப்", "sundrop ennai"],
     [("1l", 12, 1, 170), ("5l", 2, 1, 820)]),
    ("CATCHHALDI", "Catch", "Catch Turmeric Powder", "spices", ["catch haldi", "catch turmeric", "haldi", "कैच हल्दी", "கேட்ச் மஞ்சள்", "manjal thool"],
     [("100g", 12, 5, 35), ("200g", 12, 5, 66)]),
    ("KITCHENKING", "Everest", "Everest Kitchen King", "spices", ["kitchen king", "everest kitchen king", "किचन किंग", "கிச்சன் கிங்"],
     [("50g", 12, 10, 48), ("100g", 12, 5, 92)]),
    ("MDHGARAM", "MDH", "MDH Garam Masala", "spices", ["mdh garam masala", "mdh", "garam masala", "एमडीएच", "எம்டிஎச்"],
     [("50g", 12, 10, 45), ("100g", 12, 5, 85)]),
    ("EVERESTCHILLI", "Everest", "Everest Chilli Powder", "spices",
     ["everest chilli", "everest mirchi", "everest", "एवरेस्ट", "எவரெஸ்ட்"],
     [("100g", 12, 5, 40), ("200g", 12, 5, 76)]),
    ("TATASALT", "Tata", "Tata Salt", "spices", ["tata salt", "tata namak", "टाटा नमक", "டாடா உப்பு"],
     [("1kg", 10, 5, 28)]),
]


def products() -> list[dict]:
    out = []
    for code, brand, name, cat, aliases, packs in CATALOGUE:
        for pack, upb, bpc, mrp in packs:
            out.append({"sku": f"{code}-{pack.upper()}", "brand": brand, "name": name, "category": cat,
                        "pack_size": pack, "units_per_box": upb, "boxes_per_carton": bpc, "mrp": mrp,
                        "ptr": round(upb * mrp * 0.82), "aliases": aliases})
    # substitutes: same category, other brand, price per box within 15%, two closest
    for p in out:
        cands = [q for q in out if q["category"] == p["category"] and q["sku"].split("-")[0] != p["sku"].split("-")[0]
                 and abs(q["ptr"] - p["ptr"]) <= 0.15 * p["ptr"]]
        cands.sort(key=lambda q: (q["pack_size"] != p["pack_size"], abs(q["ptr"] - p["ptr"])))
        p["substitute_skus"] = [q["sku"] for q in cands[:2]]
    return out


DELHI_OWNERS = {"Gupta": "गुप्ता", "Sharma": "शर्मा", "Verma": "वर्मा", "Aggarwal": "अग्रवाल", "Bansal": "बंसल",
                "Jain": "जैन", "Arora": "अरोड़ा", "Malhotra": "मल्होत्रा", "Singh": "सिंह", "Yadav": "यादव",
                "Chauhan": "चौहान", "Khanna": "खन्ना", "Mittal": "मित्तल", "Goel": "गोयल", "Saxena": "सक्सेना"}
DELHI_TYPES = ["Kirana Store", "General Store", "Provision Store", "Super Mart", "Traders"]
DELHI_FIRST = ["Mahesh", "Rajesh", "Sunil", "Anil", "Vinod", "Deepak", "Manoj", "Ashok", "Pankaj", "Sanjay"]
DELHI_AREAS = ["Sector 12 Noida", "Lajpat Nagar", "Karol Bagh", "Rohini Sector 7", "Gurgaon Sector 14",
               "Dwarka Sector 10", "Laxmi Nagar", "Mayur Vihar"]
CHENNAI_OWNERS = {"Murugan": "முருகன்", "Lakshmi": "லட்சுமி", "Saravana": "சரவணா", "Ganesh": "கணேஷ்",
                  "Senthil": "செந்தில்", "Kumar": "குமார்", "Selvam": "செல்வம்", "Balaji": "பாலாஜி",
                  "Anand": "ஆனந்த்", "Raja": "ராஜா"}
CHENNAI_TYPES = ["Stores", "Departmental Store", "Provisions", "Super Market"]
CHENNAI_AREAS = ["T Nagar", "Mylapore", "Adyar", "Anna Nagar", "Velachery", "Tambaram"]

REPS = [
    {"rep_id": "rep1", "name": "Ramesh", "languages": ["hi", "en"], "beat_ids": ["B-DEL-1"], "manager_id": "mgr1"},
    {"rep_id": "rep2", "name": "Suresh", "languages": ["hi", "en"], "beat_ids": ["B-DEL-2"], "manager_id": "mgr1"},
    {"rep_id": "rep3", "name": "Vikas", "languages": ["hi", "en"], "beat_ids": ["B-DEL-3"], "manager_id": "mgr1"},
    {"rep_id": "rep4", "name": "Priya", "languages": ["ta", "en"], "beat_ids": ["B-CHE-1"], "manager_id": "mgr2"},
    {"rep_id": "rep5", "name": "Karthik", "languages": ["ta", "en"], "beat_ids": ["B-CHE-2"], "manager_id": "mgr2"},
]
MANAGERS = [{"manager_id": "mgr1", "name": "Anil", "area": "Delhi NCR"},
            {"manager_id": "mgr2", "name": "Lakshmi", "area": "Chennai"}]
BEATS = ["B-DEL-1", "B-DEL-2", "B-DEL-3", "B-CHE-1", "B-CHE-2"]

# hand-made demo shops (ids referenced by eval scenarios and the demo script)
DEMO_SHOPS = {
    "R-014": {"name": "Gupta Kirana Store", "owner_name": "Mahesh Gupta", "area": "Sector 12 Noida",
              "credit_limit": 50000, "outstanding": 42000, "oldest_overdue_days": 0,
              "aliases": ["gupta kirana", "gupta ji ki dukaan", "गुप्ता किराना", "गुप्ता जी की दुकान"]},
    "R-003": {"name": "Sharma General Store", "owner_name": "Rajesh Sharma", "area": "Lajpat Nagar",
              "credit_limit": 80000, "outstanding": 30000, "oldest_overdue_days": 52,
              "aliases": ["sharma general", "sharma ji ki dukaan", "शर्मा जनरल स्टोर"]},
    "R-022": {"name": "Bansal Traders", "owner_name": "Sunil Bansal", "area": "Karol Bagh",
              "credit_limit": 120000, "outstanding": 20000, "oldest_overdue_days": 0,
              "aliases": ["bansal traders", "bansal ji ki dukaan", "बंसल ट्रेडर्स"]},
    "R-041": {"name": "Murugan Stores", "owner_name": "S. Murugan", "area": "T Nagar",
              "credit_limit": 100000, "outstanding": 25000, "oldest_overdue_days": 0,
              "aliases": ["murugan stores", "murugan kadai", "முருகன் ஸ்டோர்ஸ்", "முருகன் கடை"]},
}


def shops(skus: list[str]) -> list[dict]:
    delhi = [(o, t) for o in DELHI_OWNERS for t in DELHI_TYPES]
    chennai = [(o, t) for o in CHENNAI_OWNERS for t in CHENNAI_TYPES]
    rng.shuffle(delhi)
    rng.shuffle(chennai)
    taken = {d["name"] for d in DEMO_SHOPS.values()}
    delhi = [x for x in delhi if f"{x[0]} {x[1]}" not in taken]
    chennai = [x for x in chennai if f"{x[0]} {x[1]}" not in taken]
    out = []
    for i in range(1, 61):
        rid, beat = f"R-{i:03d}", BEATS[(i - 1) // 12]
        if rid in DEMO_SHOPS:
            shop = {**DEMO_SHOPS[rid]}
        elif beat.startswith("B-DEL"):
            owner, kind = delhi.pop()
            shop = {"name": f"{owner} {kind}", "owner_name": f"{rng.choice(DELHI_FIRST)} {owner}",
                    "area": rng.choice(DELHI_AREAS),
                    "aliases": [f"{owner.lower()} {kind.split()[0].lower()}", f"{owner.lower()} ji ki dukaan",
                                f"{DELHI_OWNERS[owner]} {kind}"]}
        else:
            owner, kind = chennai.pop()
            shop = {"name": f"{owner} {kind}", "owner_name": owner, "area": rng.choice(CHENNAI_AREAS),
                    "aliases": [f"{owner.lower()} {kind.split()[0].lower()}", f"{owner.lower()} kadai",
                                f"{CHENNAI_OWNERS[owner]} கடை"]}
        if "credit_limit" not in shop:
            limit = rng.choice(range(20000, 150001, 10000))
            shop |= {"credit_limit": limit, "outstanding": int(limit * rng.uniform(0.1, 0.95)) // 100 * 100,
                     "oldest_overdue_days": rng.choice([0] * 9 + [rng.randint(46, 90)])}
        out.append({"retailer_id": rid, "beat_id": beat, "status": "active", **shop,
                    "usual_items": usual_items(rid, skus)})
    return out


def usual_items(rid: str, skus: list[str]) -> list[dict]:
    """Simulate 90 days of weekly orders from 8 favourite SKUs; usual = top 5 by frequency."""
    favourites = rng.sample(skus, 8)
    if rid == "R-014":
        favourites[:3] = ["PARLEG-70G", "MAGGI-70G", "SURFEXCEL-1KG"]
    count, boxes = Counter(), defaultdict(list)
    for _ in range(13):
        for sku in rng.sample(favourites, rng.randint(3, 6)):
            count[sku] += 1
            boxes[sku].append(rng.randint(2, 12))
    if rid == "R-014":  # demo: Gupta ji reliably takes these
        for sku, qty in [("PARLEG-70G", 10), ("MAGGI-70G", 60), ("SURFEXCEL-1KG", 4)]:
            count[sku] = 13
            boxes[sku] = [qty]
    return [{"sku": s, "avg_boxes": round(sum(boxes[s]) / len(boxes[s]), 1)} for s, _ in count.most_common(5)]


def inventory(skus: list[str]) -> list[dict]:
    fixed = {"SURFEXCEL-1KG": 0, "TATATEA-1KG": 4, "YIPPEE-70G": 30}  # demo: out / short / short
    out = []
    for sku in skus:
        if sku in fixed:
            avail = fixed[sku]
        elif rng.random() < 0.1:
            avail = rng.choice([0, rng.randint(1, 5)])
        else:
            avail = rng.randint(80, 600)
        out.append({"sku": sku, "available": avail, "reserved": 0})
    return out


SCHEMES = [
    {"scheme_id": "S1", "name": "Parle-G 70g: 10 boxes + 1 free", "type": "free_goods", "sku": "PARLEG-70G",
     "min_boxes": 10, "free_boxes": 1},
    {"scheme_id": "S2", "name": "5% off detergents above Rs 5,000", "type": "percent", "category": "detergent",
     "min_value": 5000, "pct": 5},
    {"scheme_id": "S3", "name": "Maggi 70g: 5 cartons + 2 boxes free", "type": "free_goods", "sku": "MAGGI-70G",
     "min_boxes": 60, "free_boxes": 2},
    {"scheme_id": "S4", "name": "Colgate 3% off on 10+ boxes", "type": "percent", "brand": "Colgate",
     "min_boxes": 10, "pct": 3},
]

# placed orders relative to load time; R-022's order this morning powers the duplicate-order demo
RECENT_ORDERS = [
    {"order_id": "O-SEED01", "retailer_id": "R-022", "rep_id": "rep2", "session_id": "seed", "status": "PLACED",
     "placed_hours_ago": 3, "lines": [{"sku": "PARLEG-70G", "boxes": 10}, {"sku": "MAGGI-70G", "boxes": 24},
                                      {"sku": "LUX-100G", "boxes": 6}]},
]


def generate() -> dict:
    prods = products()
    skus = [p["sku"] for p in prods]
    return {"products": prods, "retailers": shops(skus), "inventory": inventory(skus), "schemes": SCHEMES,
            "reps": REPS, "managers": MANAGERS, "orders": RECENT_ORDERS}


def write_firestore(data: dict) -> None:
    from dotenv import load_dotenv
    from google.cloud import firestore

    load_dotenv()
    db = firestore.Client()
    keys = {"products": "sku", "retailers": "retailer_id", "inventory": "sku", "schemes": "scheme_id",
            "reps": "rep_id", "managers": "manager_id"}
    for coll, key in keys.items():
        docs = data[coll]
        for i in range(0, len(docs), 400):
            batch = db.batch()
            for d in docs[i:i + 400]:
                batch.set(db.collection(coll).document(d[key]), d)
            batch.commit()
        print(f"firestore: {coll} {len(docs)}")
    from dms.config import RULES
    db.collection("config").document("rules").set(RULES.model_dump())


if __name__ == "__main__":
    data = generate()
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{OUT.name}: {len(data['products'])} products, {len(data['retailers'])} shops")
    if "--firestore" in sys.argv:
        sys.path.insert(0, str(Path(__file__).parent.parent))
        write_firestore(data)
