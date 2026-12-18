"""
Seeds the database with the same demo content the frontend currently ships as
hardcoded placeholder data (src/data/*.js + the Journal/Careers page stubs),
using the already-vetted local image files in the frontend's src/assets/
instead of re-fetching anything from Unsplash.

Usage:
    python manage.py seed_demo_data
    python manage.py seed_demo_data --assets-dir "D:/path/to/joza-bloom-fe/src/assets"
"""

import datetime
from pathlib import Path

from django.core.files import File
from django.core.management.base import BaseCommand, CommandError
from django.utils.text import slugify

from apps.academy.models import Course, Educator
from apps.careers.models import Vacancy
from apps.events.models import Event
from apps.journal.models import Article
from apps.salon.models import HairSubcategory, PriceListItem, Professional, ServiceCategory
from apps.shop.models import Category, Product


def attach_image(instance, field_name, assets_dir, relative_path):
    if not relative_path:
        return
    field = getattr(instance, field_name)
    if field:
        return  # already has an image — don't overwrite on re-run
    path = assets_dir / relative_path
    if not path.exists():
        return
    with path.open("rb") as fh:
        field.save(path.name, File(fh), save=True)


class Command(BaseCommand):
    help = "Seed salon/shop/academy/events/journal/careers with the frontend's placeholder content."

    def add_arguments(self, parser):
        default_dir = Path(__file__).resolve().parents[5] / "joza-bloom-fe" / "src" / "assets"
        parser.add_argument(
            "--assets-dir",
            default=str(default_dir),
            help="Path to joza-bloom-fe/src/assets (default: sibling frontend repo).",
        )

    def handle(self, *args, **options):
        assets_dir = Path(options["assets_dir"])
        if not assets_dir.exists():
            raise CommandError(
                f"Assets directory not found: {assets_dir}\n"
                "Pass --assets-dir pointing at joza-bloom-fe/src/assets."
            )

        counts = {}
        counts["salon categories"] = self.seed_salon_categories()
        counts["hair subcategories"] = self.seed_hair_subcategories()
        counts["professionals"] = self.seed_professionals(assets_dir)
        counts["price list items"] = self.seed_price_list()
        counts["shop categories"] = self.seed_shop_categories()
        counts["products"] = self.seed_products(assets_dir)
        counts["educators"] = self.seed_educators(assets_dir)
        counts["courses"] = self.seed_courses()
        counts["events"] = self.seed_events(assets_dir)
        counts["articles"] = self.seed_articles(assets_dir)
        counts["vacancies"] = self.seed_vacancies()

        self.stdout.write(self.style.SUCCESS("Seed complete:"))
        for label, (created, total) in counts.items():
            self.stdout.write(f"  {label}: {created} created, {total} total")

    # ---- salon ----------------------------------------------------------

    def seed_salon_categories(self):
        rows = [
            ("hair", "scissors", "Hair", "From cuts to colour & styling."),
            ("nails", "hand", "Nails", "Manicure, pedicure & nail art."),
            ("spa", "flower-2", "Spa", "Relaxing massages & body treatments."),
            ("skin", "droplets", "Skin", "Facials & advanced skincare."),
            ("wellness", "heart-handshake", "Wellness", "Holistic care for mind & body."),
        ]
        created_count = 0
        for order, (key, icon, title, description) in enumerate(rows):
            _, created = ServiceCategory.objects.get_or_create(
                key=key,
                defaults={"title": title, "description": description, "icon": icon, "order": order},
            )
            created_count += int(created)
        return created_count, ServiceCategory.objects.count()

    def seed_hair_subcategories(self):
        names = [
            "Afro & textured hair",
            "Natural hair care",
            "Braids / protective styling",
            "Wigs / weaves / extensions",
            "Hair treatments",
            "Styling",
        ]
        created_count = 0
        for order, name in enumerate(names):
            _, created = HairSubcategory.objects.get_or_create(name=name, defaults={"order": order})
            created_count += int(created)
        return created_count, HairSubcategory.objects.count()

    def seed_professionals(self, assets_dir):
        rows = [
            ("Chidinma A.", "Senior Hair Stylist — Afro & Textured Hair", "salon/stylist-chidinma.jpg"),
            ("Marcus T.", "Braids & Protective Styling Specialist", "salon/stylist-marcus.jpg"),
            ("Elena V.", "Nail Technician", "salon/nail-tech-elena.jpg"),
            ("Sade O.", "Spa & Wellness Therapist", "salon/spa-therapist-sade.jpg"),
        ]
        created_count = 0
        for order, (name, role, image) in enumerate(rows):
            professional, created = Professional.objects.get_or_create(
                name=name, defaults={"role": role, "order": order}
            )
            attach_image(professional, "image", assets_dir, image)
            created_count += int(created)
        return created_count, Professional.objects.count()

    def seed_price_list(self):
        rows = [
            ("hair", "Wash, treat & style", 45),
            ("hair", "Braids / protective styling", 80),
            ("hair", "Wig install & customisation", 65),
            ("hair", "Silk press", 55),
            ("nails", "Classic manicure", 28),
            ("nails", "Gel pedicure", 38),
            ("skin", "Signature facial", 60),
            ("skin", "Brow shape & tint", 22),
            ("spa", "60-min massage", 70),
            ("wellness", "Holistic wellness session", 55),
        ]
        created_count = 0
        for order, (category_key, service, price) in enumerate(rows):
            category = ServiceCategory.objects.get(key=category_key)
            _, created = PriceListItem.objects.get_or_create(
                category=category, service=service, defaults={"price": price, "order": order}
            )
            created_count += int(created)
        return created_count, PriceListItem.objects.count()

    # ---- shop -------------------------------------------------------------

    def seed_shop_categories(self):
        names = [
            "Haircare",
            "Wigs & Extensions",
            "Beauty",
            "Skincare",
            "Body & Wellness",
            "Nails",
            "Accessories",
            "African & Multicultural Brands",
        ]
        created_count = 0
        for order, name in enumerate(names):
            _, created = Category.objects.get_or_create(
                slug=slugify(name), defaults={"name": name, "order": order}
            )
            created_count += int(created)
        return created_count, Category.objects.count()

    def seed_products(self, assets_dir):
        rows = [
            (
                "nourish-repair-shampoo", "Nourish & Repair Shampoo", "Haircare", 18.0, "Best seller",
                "shop/nourish-repair-shampoo.jpg",
                "A sulphate-free cleansing shampoo formulated for Afro and textured hair, restoring "
                "moisture and softness from root to tip.",
                [],
            ),
            (
                "hydrating-conditioner", "Hydrating Conditioner", "Haircare", 19.0, "",
                "shop/hydrating-conditioner.jpg",
                "Deep-conditioning formula that detangles and locks in moisture for curl definition.",
                [],
            ),
            (
                "bloom-hair-growth-oil", "Bloom Hair Growth Oil", "Haircare", 22.0, "New",
                "shop/bloom-hair-growth-oil.jpg",
                "A lightweight, nutrient-rich oil that promotes hair growth, strengthens strands and "
                "adds natural shine. Suitable for all hair types.",
                [
                    "Promotes healthy hair growth",
                    "Strengthens & reduces breakage",
                    "Nourishes scalp and improves thickness",
                    "Suitable for all hair types",
                ],
            ),
            (
                "intensive-repair-hair-mask", "Intensive Repair Hair Mask", "Haircare", 26.0, "",
                "shop/intensive-repair-mask.jpg",
                "Weekly treatment mask for dry, damaged or chemically treated hair.",
                [],
            ),
            (
                "curl-defining-cream", "Curl Defining Cream", "Haircare", 17.5, "",
                "shop/curl-defining-cream.jpg",
                "Anti-frizz cream that defines curls and coils without weighing hair down.",
                [],
            ),
            (
                "silk-press-ready-wig", "Silk Press-Ready Lace Wig", "Wigs & Extensions", 145.0,
                "Best seller", "shop/silk-press-wig.jpg",
                "100% human hair lace-front wig, pre-plucked hairline, ready to install.",
                [],
            ),
            (
                "radiant-glow-serum", "Radiant Glow Face Serum", "Skincare", 32.0, "",
                "shop/bloom-hair-growth-oil.jpg",
                "Vitamin C serum for brightening and evening skin tone across all skin types.",
                [],
            ),
            (
                "shea-body-butter", "Whipped Shea Body Butter", "Body & Wellness", 15.0, "Best seller",
                "shop/shea-body-butter.jpg",
                "Rich, fast-absorbing body butter made with raw shea and botanical oils.",
                [],
            ),
            (
                "gel-nail-polish-set", "Gel Nail Polish Set", "Nails", 24.0, "",
                "shop/gel-nail-polish-set.jpg",
                "6-shade gel polish set curated from JOZA Bloom's signature seasonal palette.",
                [],
            ),
            (
                "satin-bonnet", "Satin Sleep Bonnet", "Accessories", 12.0, "",
                "events/bloom-masterclass.jpg",
                "Adjustable satin-lined bonnet to protect curls and coils overnight.",
                [],
            ),
            (
                "edge-control-gel", "Edge Control Gel", "Haircare", 9.5, "",
                "shop/edge-control-gel.jpg",
                "Strong-hold, flake-free edge control with a natural finish.",
                [],
            ),
            (
                "clip-in-extensions", "Clip-In Extensions, 20\"", "Wigs & Extensions", 89.0, "",
                "shop/clip-in-extensions.jpg",
                "Double-wefted, 100% human hair clip-ins for instant length and volume.",
                [],
            ),
        ]
        created_count = 0
        for slug, name, category_name, price, badge, image, description, features in rows:
            category = Category.objects.get(name=category_name)
            product, created = Product.objects.get_or_create(
                slug=slug,
                defaults={
                    "name": name,
                    "category": category,
                    "price": price,
                    "badge": badge,
                    "description": description,
                    "features": features,
                },
            )
            attach_image(product, "image", assets_dir, image)
            created_count += int(created)
        return created_count, Product.objects.count()

    # ---- academy ------------------------------------------------------------

    def seed_educators(self, assets_dir):
        rows = [
            ("Chidinma A.", "Textured hair & natural hair care", "salon/stylist-chidinma.jpg"),
            ("Marcus T.", "Braiding & protective styling", "salon/stylist-marcus.jpg"),
            ("Guest Educators", "Rotating industry specialists", "academy/guest-educators.jpg"),
        ]
        created_count = 0
        for order, (name, speciality, image) in enumerate(rows):
            educator, created = Educator.objects.get_or_create(
                name=name, defaults={"speciality": speciality, "order": order}
            )
            attach_image(educator, "image", assets_dir, image)
            created_count += int(created)
        return created_count, Educator.objects.count()

    def seed_courses(self):
        rows = [
            (
                "Textured Hair Foundations", "Course", "Beginner–Intermediate", "Chidinma A.",
                datetime.date(2026, 11, 14), "JOZA Bloom Studio, London", "2 days", 350.0,
                "A foundational course in working with Afro and textured hair — consultation, "
                "moisture science, cutting and styling techniques for natural hair.",
            ),
            (
                "Advanced Braiding Masterclass", "Masterclass", "Intermediate–Advanced", "Marcus T.",
                datetime.date(2026, 12, 3), "JOZA Bloom Studio, London", "1 day", 220.0,
                "Hands-on masterclass covering intricate braiding patterns, tension control and "
                "finishing for long-lasting protective styles.",
            ),
            (
                "Wig Customisation & Beauty Business Essentials", "Course", "All levels", None,
                datetime.date(2027, 1, 18), "Online + In-person", "2 days", 300.0,
                "Learn professional wig customisation alongside practical guidance on pricing, "
                "client care and running a beauty business.",
            ),
        ]
        created_count = 0
        for title, type_, level, educator_name, date, location, duration, price, description in rows:
            educator = Educator.objects.filter(name=educator_name).first() if educator_name else None
            _, created = Course.objects.get_or_create(
                title=title,
                defaults={
                    "type": type_,
                    "level": level,
                    "educator": educator,
                    "date": date,
                    "location": location,
                    "duration": duration,
                    "price": price,
                    "description": description,
                },
            )
            created_count += int(created)
        return created_count, Course.objects.count()

    # ---- events -------------------------------------------------------------

    def seed_events(self, assets_dir):
        rows = [
            (
                "Bloom Masterclass Live — Spring Edition", "confirmed", "22 Mar 2027",
                "JOZA Bloom Studio, London",
                "A live masterclass series featuring guest educators across hair artistry and beauty.",
                "events/bloom-masterclass.jpg",
            ),
            (
                "Textured Hair Artistry Showcase", "planned", "Summer 2027 (date TBC)", "London",
                "A showcase concept celebrating creative textured-hair artistry — details to follow.",
                "events/textured-hair-showcase.jpg",
            ),
            (
                "JOZA Bloom Hair & Beauty Showcase", "past", "Oct 2026", "",
                "",
                "events/hair-beauty-showcase-2026.jpg",
            ),
            (
                "Afro-Caribbean Hair & Beauty Experience", "past", "Jun 2026", "",
                "",
                "events/afro-caribbean-experience.jpg",
            ),
        ]
        created_count = 0
        for title, status, date, location, description, image in rows:
            event, created = Event.objects.get_or_create(
                title=title,
                defaults={
                    "status": status,
                    "date": date,
                    "location": location,
                    "description": description,
                },
            )
            attach_image(event, "image", assets_dir, image)
            created_count += int(created)

        concepts = [
            "Bloom Runway – Hair × Fashion",
            "JOZA Bloom Editorial Productions",
            "African Beauty & Culture Showcase",
            "Annual JOZA Bloom Hair • Beauty • Culture Show",
        ]
        for title in concepts:
            _, created = Event.objects.get_or_create(title=title, defaults={"status": "concept"})
            created_count += int(created)

        return created_count, Event.objects.count()

    # ---- journal --------------------------------------------------------------

    def seed_articles(self, assets_dir):
        rows = [
            (
                "A guide to protective styling this winter", datetime.date(2026, 9, 12),
                "shop/clip-in-extensions.jpg",
            ),
            (
                "Inside the JOZA Bloom Academy: what to expect", datetime.date(2026, 9, 3),
                "home/academy-world.jpg",
            ),
            (
                "Building JOZA Creative: our first showcase, one year on", datetime.date(2026, 8, 20),
                "events/hair-beauty-showcase-2026.jpg",
            ),
        ]
        created_count = 0
        for title, published_at, image in rows:
            article, created = Article.objects.get_or_create(
                slug=slugify(title)[:220], defaults={"title": title, "published_at": published_at}
            )
            attach_image(article, "image", assets_dir, image)
            created_count += int(created)
        return created_count, Article.objects.count()

    # ---- careers ------------------------------------------------------------

    def seed_vacancies(self):
        rows = [
            ("Senior Hair Stylist — Afro & Textured Hair", "London Studio", "Full-time",
             datetime.date(2026, 10, 31)),
            ("Marketplace Operations Coordinator", "London / Hybrid", "Full-time",
             datetime.date(2026, 11, 15)),
            ("Academy Programme Assistant", "London Studio", "Part-time",
             datetime.date(2026, 11, 8)),
        ]
        created_count = 0
        for title, location, hours, closing_date in rows:
            _, created = Vacancy.objects.get_or_create(
                title=title, defaults={"location": location, "hours": hours, "closing_date": closing_date}
            )
            created_count += int(created)
        return created_count, Vacancy.objects.count()
