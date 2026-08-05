"""
Management command: python manage.py seed_data

Wipes and repopulates the catalog with realistic demo data so the chatbot
has something meaningful to talk about immediately after setup.
"""
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils.text import slugify

from products.models import Category, Brand, Product


CATEGORIES = [
    ("Smartphones", "bi-phone"),
    ("Laptops", "bi-laptop"),
    ("Headphones", "bi-headphones"),
    ("Smart Watches", "bi-smartwatch"),
    ("Cameras", "bi-camera"),
    ("Accessories", "bi-usb-plug"),
]

BRANDS = [
    "Apple", "Samsung", "Sony", "Dell", "HP", "Lenovo", "Google",
    "Bose", "Garmin", "Canon", "Anker", "Logitech",
]

# (name, category, brand, price, discount_price, description, specs, stock, rating, reviews, tags, image_seed)
PRODUCTS = [
    ("iPhone 16 Pro", "Smartphones", "Apple", 1199.00, 1099.00,
     "The iPhone 16 Pro delivers a stunning titanium design, the powerful A18 Pro chip, and a "
     "pro-grade camera system with 5x telephoto zoom. Perfect for photography enthusiasts and "
     "power users who want the best iOS has to offer.",
     {"Display": "6.3\" Super Retina XDR", "Chip": "A18 Pro", "RAM": "8GB", "Storage": "256GB",
      "Camera": "48MP Triple Camera", "Battery": "Up to 27h video"},
     18, 4.8, 342, "flagship, camera, ios, premium", "iphone16pro"),

    ("iPhone 16", "Smartphones", "Apple", 899.00, None,
     "The standard iPhone 16 brings flagship performance to a more accessible price point, with "
     "a durable aluminum frame and an excellent dual-camera system for everyday photography.",
     {"Display": "6.1\" Super Retina XDR", "Chip": "A18", "RAM": "6GB", "Storage": "128GB",
      "Camera": "48MP Dual Camera", "Battery": "Up to 22h video"},
     32, 4.6, 218, "ios, everyday, camera", "iphone16"),

    ("Galaxy S25 Ultra", "Smartphones", "Samsung", 1299.00, 1149.00,
     "Samsung's most powerful smartphone with a 200MP camera, built-in S Pen, and a massive "
     "6.9-inch AMOLED display. Built for productivity and stunning photography alike.",
     {"Display": "6.9\" Dynamic AMOLED 2X", "Chip": "Snapdragon 8 Gen 4", "RAM": "12GB",
      "Storage": "512GB", "Camera": "200MP Quad Camera", "S Pen": "Included"},
     14, 4.7, 401, "android, s-pen, camera, flagship, amoled", "galaxys25ultra"),

    ("Galaxy S25", "Smartphones", "Samsung", 799.00, 719.00,
     "A compact flagship with flagship-level performance, a bright AMOLED screen, and Samsung's "
     "latest Galaxy AI features baked right in.",
     {"Display": "6.2\" Dynamic AMOLED 2X", "Chip": "Snapdragon 8 Gen 4", "RAM": "8GB",
      "Storage": "256GB", "Camera": "50MP Triple Camera"},
     26, 4.5, 156, "android, compact, amoled, ai", "galaxys25"),

    ("Pixel 9 Pro", "Smartphones", "Google", 999.00, None,
     "Google's Pixel 9 Pro combines a clean Android experience with the best-in-class computational "
     "photography and on-device Gemini AI features.",
     {"Display": "6.3\" LTPO OLED", "Chip": "Tensor G4", "RAM": "16GB", "Storage": "256GB",
      "Camera": "50MP Triple Camera"},
     20, 4.6, 189, "android, ai, clean-software, camera", "pixel9pro"),

    ("Galaxy A55", "Smartphones", "Samsung", 449.00, 399.00,
     "A great value mid-range smartphone with a vibrant AMOLED display and all-day battery life, "
     "ideal for budget-conscious shoppers who still want a premium feel.",
     {"Display": "6.6\" AMOLED", "Chip": "Exynos 1480", "RAM": "8GB", "Storage": "128GB",
      "Camera": "50MP Triple Camera"},
     40, 4.3, 98, "budget, amoled, mid-range", "galaxya55"),

    ("MacBook Pro 14 M4", "Laptops", "Apple", 1999.00, 1849.00,
     "The MacBook Pro 14-inch with the M4 chip offers exceptional performance for creative "
     "professionals, developers, and power users, with a gorgeous Liquid Retina XDR display.",
     {"CPU": "Apple M4 Pro", "RAM": "18GB", "Storage": "512GB SSD", "Display": "14.2\" Liquid Retina XDR",
      "Battery": "Up to 18h", "Weight": "1.6kg"},
     12, 4.9, 276, "professional, creative, macos, premium", "macbookpro14"),

    ("MacBook Air 13 M3", "Laptops", "Apple", 1099.00, 999.00,
     "Thin, light, and fanless, the MacBook Air M3 is perfect for students and everyday productivity "
     "with all-day battery life and a stunning Retina display.",
     {"CPU": "Apple M3", "RAM": "8GB", "Storage": "256GB SSD", "Display": "13.6\" Liquid Retina",
      "Battery": "Up to 18h", "Weight": "1.24kg"},
     25, 4.7, 312, "lightweight, student, macos, everyday", "macbookair13"),

    ("Dell XPS 15", "Laptops", "Dell", 1799.00, 1599.00,
     "A premium Windows ultrabook with a stunning InfinityEdge display, powerful Intel processor, "
     "and a sleek CNC-machined aluminum chassis for professionals on the go.",
     {"CPU": "Intel Core Ultra 9", "RAM": "32GB", "Storage": "1TB SSD", "GPU": "RTX 4060",
      "Display": "15.6\" 3.5K OLED"},
     9, 4.6, 143, "windows, professional, oled, powerful", "dellxps15"),

    ("HP Omen 16", "Laptops", "HP", 1499.00, 1349.00,
     "A dedicated gaming laptop with a high-refresh display and serious graphics horsepower, built "
     "to handle the latest AAA titles at high settings.",
     {"CPU": "AMD Ryzen 9", "RAM": "16GB", "Storage": "1TB SSD", "GPU": "RTX 4070",
      "Display": "16\" QHD 240Hz", "Cooling": "Tri-fan Cryo Chamber"},
     15, 4.5, 201, "gaming, high-refresh, rtx, powerful", "hpomen16"),

    ("Lenovo Legion Pro 7", "Laptops", "Lenovo", 2199.00, 1999.00,
     "A top-tier gaming laptop built for enthusiasts, packing a flagship GPU and a blazing-fast "
     "display for competitive esports and demanding AAA games alike.",
     {"CPU": "Intel Core i9", "RAM": "32GB", "Storage": "2TB SSD", "GPU": "RTX 4080",
      "Display": "16\" QHD+ 240Hz"},
     6, 4.8, 87, "gaming, flagship, rtx, esports", "legionpro7"),

    ("Lenovo ThinkPad X1 Carbon", "Laptops", "Lenovo", 1649.00, None,
     "The business standard: legendary ThinkPad durability, a comfortable keyboard, and enterprise "
     "security features in an ultra-portable magnesium chassis.",
     {"CPU": "Intel Core Ultra 7", "RAM": "16GB", "Storage": "512GB SSD", "Display": "14\" 2.8K OLED",
      "Weight": "1.12kg"},
     17, 4.7, 165, "business, portable, durable, professional", "thinkpadx1"),

    ("HP Pavilion 15", "Laptops", "HP", 649.00, 579.00,
     "A dependable everyday laptop for browsing, schoolwork, and office tasks, offering solid "
     "performance at a budget-friendly price.",
     {"CPU": "Intel Core i5", "RAM": "8GB", "Storage": "512GB SSD", "Display": "15.6\" FHD"},
     35, 4.2, 122, "budget, everyday, student", "hppavilion15"),

    ("Sony WH-1000XM6", "Headphones", "Sony", 449.00, 399.00,
     "Industry-leading noise cancellation meets exceptional sound quality in Sony's flagship "
     "over-ear headphones, with 30-hour battery life and crystal-clear call quality.",
     {"Type": "Over-ear, Wireless", "ANC": "Yes, Adaptive", "Battery": "30 hours",
      "Bluetooth": "5.3", "Weight": "250g"},
     22, 4.9, 512, "noise-cancelling, wireless, premium, travel", "sonywh1000xm6"),

    ("Bose QuietComfort Ultra", "Headphones", "Bose", 429.00, 379.00,
     "Bose's most immersive noise cancellation yet, paired with spatial audio for a rich, "
     "three-dimensional soundstage. A favorite among frequent flyers.",
     {"Type": "Over-ear, Wireless", "ANC": "Yes, Immersive", "Battery": "24 hours",
      "Bluetooth": "5.3"},
     19, 4.8, 289, "noise-cancelling, spatial-audio, travel, premium", "boseqcultra"),

    ("AirPods Pro 3", "Headphones", "Apple", 249.00, 219.00,
     "Apple's flagship earbuds with adaptive noise cancellation, transparency mode, and seamless "
     "integration across all your Apple devices.",
     {"Type": "In-ear, True Wireless", "ANC": "Yes, Adaptive", "Battery": "6h (30h with case)",
      "Chip": "H2"},
     45, 4.7, 634, "earbuds, wireless, ios, compact", "airpodspro3"),

    ("Sony WF-1000XM5", "Headphones", "Sony", 299.00, None,
     "Compact true wireless earbuds with best-in-class noise cancellation and Sony's LDAC "
     "high-resolution audio codec for audiophile-grade sound on the go.",
     {"Type": "In-ear, True Wireless", "ANC": "Yes", "Battery": "8h (24h with case)",
      "Codec": "LDAC"},
     28, 4.6, 245, "earbuds, wireless, hi-res-audio", "sonywf1000xm5"),

    ("Anker Soundcore Life Q30", "Headphones", "Anker", 79.99, 59.99,
     "Budget-friendly ANC headphones that punch well above their price, delivering solid noise "
     "cancellation and warm, bassy sound for everyday listening.",
     {"Type": "Over-ear, Wireless", "ANC": "Yes", "Battery": "40 hours", "Bluetooth": "5.2"},
     60, 4.4, 891, "budget, noise-cancelling, value, everyday", "ankerlifeq30"),

    ("Apple Watch Series 10", "Smart Watches", "Apple", 429.00, 389.00,
     "Apple's thinnest watch yet, with a larger always-on display, advanced health sensors, and "
     "deep integration with the iPhone ecosystem.",
     {"Display": "AMOLED Always-On", "Battery": "18 hours", "Water Resistance": "50m",
      "Sensors": "ECG, Blood Oxygen, Temperature"},
     24, 4.7, 356, "amoled, health, fitness, ios", "applewatch10"),

    ("Galaxy Watch 7", "Smart Watches", "Samsung", 349.00, 299.00,
     "A sleek, powerful smartwatch for Android users with comprehensive health tracking, a "
     "brilliant AMOLED screen, and long battery life.",
     {"Display": "1.5\" AMOLED", "Battery": "40 hours", "Water Resistance": "5ATM",
      "Sensors": "BioActive Sensor, ECG"},
     21, 4.5, 198, "amoled, android, health, fitness", "galaxywatch7"),

    ("Garmin Fenix 8", "Smart Watches", "Garmin", 899.00, None,
     "A rugged, GPS-loaded multisport watch built for serious athletes and outdoor adventurers, "
     "with weeks of battery life and advanced training metrics.",
     {"Display": "AMOLED", "Battery": "Up to 3 weeks (smartwatch mode)", "GPS": "Multi-band",
      "Water Resistance": "10ATM"},
     8, 4.8, 134, "outdoor, gps, fitness, rugged, amoled", "garminfenix8"),

    ("Garmin Venu 4", "Smart Watches", "Garmin", 449.00, 399.00,
     "A stylish fitness-focused smartwatch with a bright AMOLED display, on-wrist workouts, and "
     "excellent sleep and stress tracking.",
     {"Display": "AMOLED", "Battery": "Up to 10 days", "Water Resistance": "5ATM"},
     16, 4.6, 112, "fitness, amoled, sleep-tracking", "garminvenu4"),

    ("Canon EOS R8", "Cameras", "Canon", 1499.00, 1349.00,
     "A lightweight full-frame mirrorless camera that punches above its class, offering excellent "
     "autofocus and 4K video for content creators and enthusiasts.",
     {"Sensor": "24.2MP Full-Frame CMOS", "Video": "4K 60p", "ISO": "100-102400",
      "Weight": "461g"},
     7, 4.7, 76, "mirrorless, full-frame, video, content-creation", "canoneosr8"),

    ("Sony Alpha A7 IV", "Cameras", "Sony", 2499.00, 2299.00,
     "A versatile hybrid full-frame mirrorless camera loved by professionals for its exceptional "
     "image quality, robust autofocus, and pro-grade video capabilities.",
     {"Sensor": "33MP Full-Frame CMOS", "Video": "4K 60p", "ISO": "100-51200",
      "Stabilization": "5-axis IBIS"},
     5, 4.9, 210, "professional, full-frame, hybrid, video", "sonya7iv"),

    ("Canon PowerShot G7X III", "Cameras", "Canon", 749.00, 649.00,
     "A pocketable compact camera favored by vloggers, with a bright lens and flip-up screen for "
     "easy selfie framing and livestreaming.",
     {"Sensor": "20.1MP 1-inch CMOS", "Video": "4K 30p", "Zoom": "4.2x Optical"},
     13, 4.4, 158, "compact, vlogging, portable", "canong7x3"),

    ("Anker 737 Power Bank", "Accessories", "Anker", 149.99, 119.99,
     "A high-capacity 24,000mAh power bank with fast 140W charging, capable of powering a laptop "
     "and phone simultaneously on a single trip.",
     {"Capacity": "24,000mAh", "Output": "140W Max", "Ports": "2x USB-C, 1x USB-A"},
     38, 4.6, 421, "power-bank, fast-charging, travel", "anker737"),

    ("Logitech MX Master 3S", "Accessories", "Logitech", 99.99, 84.99,
     "The gold standard wireless mouse for productivity, with an ultra-precise sensor, silent "
     "clicks, and seamless multi-device switching.",
     {"Sensor": "8000 DPI", "Battery": "Up to 70 days", "Connectivity": "Bluetooth, USB Receiver"},
     50, 4.8, 674, "productivity, wireless, ergonomic, office", "mxmaster3s"),

    ("Anker 65W GaN Charger", "Accessories", "Anker", 49.99, 39.99,
     "A compact three-port GaN fast charger small enough to fit in your pocket, powerful enough to "
     "charge a laptop, phone, and tablet at once.",
     {"Output": "65W Max", "Ports": "2x USB-C, 1x USB-A", "Technology": "GaN II"},
     65, 4.7, 389, "charger, compact, fast-charging, travel", "anker65wgan"),

    ("Logitech G Pro X Superlight 2", "Accessories", "Logitech", 159.99, 139.99,
     "An ultra-lightweight wireless gaming mouse trusted by esports professionals, offering "
     "pinpoint accuracy and a featherweight 60g design.",
     {"Weight": "60g", "Sensor": "32K DPI HERO", "Battery": "Up to 95 hours"},
     19, 4.8, 267, "gaming, wireless, lightweight, esports", "gprox2"),
]


class Command(BaseCommand):
    help = "Seed the database with demo categories, brands, and products."

    def add_arguments(self, parser):
        parser.add_argument(
            "--flush",
            action="store_true",
            help="Delete existing products/categories/brands before seeding.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options["flush"] or True:
            self.stdout.write("Clearing existing catalog data...")
            Product.objects.all().delete()
            Category.objects.all().delete()
            Brand.objects.all().delete()

        self.stdout.write("Creating categories...")
        category_map = {}
        for name, icon in CATEGORIES:
            cat, _ = Category.objects.get_or_create(
                name=name, defaults={"slug": slugify(name), "icon": icon}
            )
            category_map[name] = cat

        self.stdout.write("Creating brands...")
        brand_map = {}
        for name in BRANDS:
            brand, _ = Brand.objects.get_or_create(name=name, defaults={"slug": slugify(name)})
            brand_map[name] = brand

        self.stdout.write("Creating products...")
        created = 0
        for entry in PRODUCTS:
            (name, category_name, brand_name, price, discount_price, description,
             specs, stock, rating, reviews, tags, image_seed) = entry

            category = category_map.get(category_name)
            if category is None:
                # Guard against a typo in the raw data table above.
                category = category_map["Accessories"]

            brand = brand_map[brand_name]
            image_url = f"https://picsum.photos/seed/{image_seed}/500/500"

            Product.objects.create(
                name=name,
                category=category,
                brand=brand,
                price=price,
                discount_price=discount_price,
                description=description,
                specifications=specs,
                stock_quantity=stock,
                rating=rating,
                review_count=reviews,
                tags=tags,
                image_url=image_url,
                is_active=True,
            )
            created += 1

        self.stdout.write(self.style.SUCCESS(
            f"Seeded {len(category_map)} categories, {len(brand_map)} brands, "
            f"and {created} products successfully."
        ))
