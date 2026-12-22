from decimal import Decimal
from django.core.management.base import BaseCommand
from products.models import Category, Product
from store_settings.models import StoreSettings


SAMPLE_CATEGORIES = [
    ("Hoodies", "Heavyweight pullovers, zip-ups, and vintage campus hoodies."),
    ("Trousers & Shorts", "Relaxed denim, cargos, tailored trousers, and vintage shorts."),
    ("T-Shirts", "Retro graphic tees, heavyweight cotton, and everyday essentials."),
    ("Bags & Backpacks", "Canvas totes, campus backpacks, and vintage crossbody bags."),
    ("Shoes", "Curated sneakers, boots, and everyday campus footwear."),
    ("Others", "Belts, caps, scarves, and unique vintage finds."),
]

SAMPLE_PRODUCTS = [
    {
        "name": "Heavyweight Charcoal Hoodie",
        "category": "Hoodies",
        "brand": "",
        "price": Decimal("950.00"),
        "size": "L",
        "color": "Charcoal",
        "condition": Product.CONDITION_EXCELLENT,
        "measurements": "Chest 60cm, Length 70cm",
        "description": "Fleece-lined pullover hoodie with double-layer hood and structured kangaroo pocket.",
        "is_featured": True,
    },
    {
        "name": "Deep Navy Zip-Up Hoodie",
        "category": "Hoodies",
        "brand": "",
        "price": Decimal("1100.00"),
        "size": "M",
        "color": "Deep Navy",
        "condition": Product.CONDITION_LIKE_NEW,
        "measurements": "Chest 56cm, Length 68cm",
        "description": "Vintage heavyweight cotton zip hoodie in deep navy with metal zipper and ribbed cuffs.",
        "is_featured": True,
    },
    {
        "name": "Relaxed Carpenter Denim Trousers",
        "category": "Trousers & Shorts",
        "brand": "",
        "price": Decimal("1200.00"),
        "size": "32",
        "color": "Slate Blue",
        "condition": Product.CONDITION_GOOD,
        "measurements": "Waist 82cm, Inseam 78cm, Leg Opening 22cm",
        "description": "Straight-leg vintage carpenter jeans with utility pocket and clean ankle drape.",
        "is_featured": True,
    },
    {
        "name": "Vintage Olive Cargo Shorts",
        "category": "Trousers & Shorts",
        "brand": "",
        "price": Decimal("720.00"),
        "size": "M",
        "color": "Olive Green",
        "condition": Product.CONDITION_EXCELLENT,
        "measurements": "Waist 80cm, Outseam 50cm",
        "description": "Relaxed cotton twill cargo shorts with side flap pockets for warm campus afternoons.",
        "is_featured": False,
    },
    {
        "name": "90s Heavyweight Washed Tee",
        "category": "T-Shirts",
        "brand": "",
        "price": Decimal("550.00"),
        "size": "L",
        "color": "Off-White",
        "condition": Product.CONDITION_EXCELLENT,
        "measurements": "Chest 56cm, Length 72cm",
        "description": "Boxy-fit 100% combed cotton vintage t-shirt with thick ribbed collar.",
        "is_featured": True,
    },
    {
        "name": "Structured Canvas Campus Backpack",
        "category": "Bags & Backpacks",
        "brand": "",
        "price": Decimal("850.00"),
        "size": "One Size",
        "color": "Natural Cream & Navy",
        "condition": Product.CONDITION_LIKE_NEW,
        "measurements": "Width 32cm, Height 44cm, Depth 14cm",
        "description": "Durable 14oz canvas backpack built for laptops, textbooks, and daily AASTU campus carry.",
        "is_featured": False,
    },
    {
        "name": "Nike Air Force 1 Low",
        "category": "Shoes",
        "brand": "Nike Air Force 1",
        "price": Decimal("2400.00"),
        "size": "42",
        "color": "White & Navy",
        "condition": Product.CONDITION_EXCELLENT,
        "measurements": "",
        "description": "Clean leather low-top sneakers with minimal creasing and solid outsole grip.",
        "is_featured": True,
    },
    {
        "name": "Braided Full-Grain Leather Belt",
        "category": "Others",
        "brand": "",
        "price": Decimal("380.00"),
        "size": "",
        "color": "",
        "condition": Product.CONDITION_GOOD,
        "measurements": "",
        "description": "Braided full-grain leather belt with solid brass buckle, fits waists 28 to 36.",
        "is_featured": False,
    },
]


class Command(BaseCommand):
    help = "Seed initial categories, sample vintage products, and default store settings for AASTU Thrifts."

    def handle(self, *args, **options):
        StoreSettings.get_solo()
        categories = {}
        for name, desc in SAMPLE_CATEGORIES:
            cat, _ = Category.objects.get_or_create(name=name, defaults={"description": desc})
            categories[name] = cat

        created_count = 0
        for item in SAMPLE_PRODUCTS:
            _, created = Product.objects.get_or_create(
                name=item["name"],
                defaults={
                    "category": categories[item["category"]],
                    "brand": item.get("brand", ""),
                    "price": item["price"],
                    "size": item["size"],
                    "color": item["color"],
                    "condition": item["condition"],
                    "measurements": item["measurements"],
                    "description": item["description"],
                    "stock_quantity": 1,
                    "availability_status": Product.STATUS_AVAILABLE,
                    "is_featured": item["is_featured"],
                },
            )
            if created:
                created_count += 1

        self.stdout.write(self.style.SUCCESS(f"Seed complete. Created {created_count} new product(s)."))
