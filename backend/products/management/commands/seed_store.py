from decimal import Decimal
from django.core.management.base import BaseCommand
from products.models import Category, Product
from store_settings.models import StoreSettings


SAMPLE_CATEGORIES = [
    ("Outerwear", "Vintage denim jackets, windbreakers, trench coats, and varsity layers."),
    ("Shirts & Tops", "Oversized flannels, retro tees, knit polos, and button-downs."),
    ("Trousers & Denim", "Relaxed-fit jeans, cargos, and tailored vintage trousers."),
    ("Sweaters & Hoodies", "Heavyweight crewnecks, cable knits, and campus hoodies."),
    ("Accessories", "Canvas totes, leather belts, caps, and scarves."),
]

SAMPLE_PRODUCTS = [
    {
        "name": "90s Washed Indigo Denim Jacket",
        "category": "Outerwear",
        "price": Decimal("1450.00"),
        "size": "L",
        "color": "Washed Indigo",
        "condition": Product.CONDITION_EXCELLENT,
        "measurements": "Chest 58cm, Length 65cm, Sleeve 62cm",
        "description": "Heavyweight 100% cotton 90s trucker jacket with natural fade, brass buttons, and reinforced seams.",
        "is_featured": True,
    },
    {
        "name": "Retro Navy Windbreaker Pullover",
        "category": "Outerwear",
        "price": Decimal("1100.00"),
        "size": "M",
        "color": "Deep Navy",
        "condition": Product.CONDITION_LIKE_NEW,
        "measurements": "Chest 56cm, Length 68cm",
        "description": "Lightweight nylon campus windbreaker with half-zip collar and side welt pockets.",
        "is_featured": True,
    },
    {
        "name": "Brushed Cotton Tartan Flannel",
        "category": "Shirts & Tops",
        "price": Decimal("680.00"),
        "size": "M",
        "color": "Terracotta & Navy",
        "condition": Product.CONDITION_EXCELLENT,
        "measurements": "Chest 54cm, Length 72cm",
        "description": "Soft double-brushed flannel shirt in warm terracotta and navy check. Ideal for cool Addis mornings.",
        "is_featured": True,
    },
    {
        "name": "Classic Cream Cable-Knit Crewneck",
        "category": "Sweaters & Hoodies",
        "price": Decimal("950.00"),
        "size": "L",
        "color": "Warm Cream",
        "condition": Product.CONDITION_LIKE_NEW,
        "measurements": "Chest 57cm, Length 67cm",
        "description": "Textured cotton-blend cable knit sweater with ribbed cuffs and relaxed drop-shoulder fit.",
        "is_featured": True,
    },
    {
        "name": "Relaxed Carpenter Denim Trousers",
        "category": "Trousers & Denim",
        "price": Decimal("1200.00"),
        "size": "32",
        "color": "Slate Blue",
        "condition": Product.CONDITION_GOOD,
        "measurements": "Waist 82cm, Inseam 78cm, Leg Opening 22cm",
        "description": "Straight-leg vintage carpenter jeans with utility pocket and clean ankle drape.",
        "is_featured": False,
    },
    {
        "name": "Heavyweight Charcoal Campus Hoodie",
        "category": "Sweaters & Hoodies",
        "price": Decimal("890.00"),
        "size": "XL",
        "color": "Charcoal",
        "condition": Product.CONDITION_EXCELLENT,
        "measurements": "Chest 62cm, Length 71cm",
        "description": "Fleece-lined pullover hoodie with double-layer hood and structured kangaroo pocket.",
        "is_featured": False,
    },
    {
        "name": "Structured Canvas Tote Bag",
        "category": "Accessories",
        "price": Decimal("420.00"),
        "size": "One Size",
        "color": "Natural Cream",
        "condition": Product.CONDITION_LIKE_NEW,
        "measurements": "Width 40cm, Height 36cm, Gusset 12cm",
        "description": "Thick 14oz cotton canvas tote built for laptops, textbooks, and daily campus carry.",
        "is_featured": False,
    },
    {
        "name": "Vintage Boxy Oxford Button-Down",
        "category": "Shirts & Tops",
        "price": Decimal("650.00"),
        "size": "S",
        "color": "Off-White",
        "condition": Product.CONDITION_VINTAGE_WEAR,
        "measurements": "Chest 51cm, Length 69cm",
        "description": "Crisp heavyweight oxford cloth shirt with subtle patina and classic button-down collar.",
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
