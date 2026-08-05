"""
Smart product retrieval service.

This is the layer that decides *which* products are relevant enough to send
to the AI. We never dump the whole catalog into a prompt -- instead we parse
lightweight signals out of the user's message (budget, category, brand,
keywords, "cheapest"/"best rated" intent) and run a scored Django ORM query.

Kept dependency-free (no external NLP libs) so the project runs with nothing
beyond `pip install -r requirements.txt`.
"""
import re
from dataclasses import dataclass, field
from typing import Optional

from django.db.models import Q, F
from django.conf import settings

from products.models import Product, Category, Brand


# Very small stopword list -- enough to strip noise words out of free text
# queries without pulling in a full NLP dependency.
STOPWORDS = {
    "the", "a", "an", "is", "are", "for", "of", "to", "me", "show", "find",
    "recommend", "suggest", "which", "what", "best", "good", "cheap",
    "cheapest", "under", "below", "less", "than", "with", "and", "or",
    "please", "want", "looking", "need", "some", "any", "in", "stock",
    "available", "compare", "vs", "versus", "product", "products",
}

# Words that hint the user wants budget-conscious sorting.
BUDGET_SORT_HINTS = {"cheap", "cheapest", "affordable", "budget", "lowest"}
PREMIUM_SORT_HINTS = {"best", "premium", "top", "flagship", "high-end", "highest"}
RATING_SORT_HINTS = {"rated", "rating", "reviews", "reviewed"}


@dataclass
class SearchIntent:
    keywords: list = field(default_factory=list)
    category: Optional[str] = None
    brand: Optional[str] = None
    max_price: Optional[float] = None
    min_price: Optional[float] = None
    sort_by_price_asc: bool = False
    sort_by_rating: bool = False
    in_stock_only: bool = False


class ProductSearchService:
    """Parses a natural-language message and returns a relevant product queryset."""

    PRICE_PATTERN = re.compile(r"\$?\s?(\d{2,6}(?:\.\d{1,2})?)")

    def __init__(self):
        self._category_names = None
        self._brand_names = None

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #
    def search(self, message: str, limit: Optional[int] = None) -> list[Product]:
        """
        Given a raw user message, return a ranked list of relevant, active
        products (already sliced to `limit`, defaulting to
        settings.MAX_PRODUCTS_IN_PROMPT).
        """
        limit = limit or settings.MAX_PRODUCTS_IN_PROMPT
        intent = self._parse_intent(message)
        queryset = Product.objects.filter(is_active=True).select_related("category", "brand")

        queryset = self._apply_filters(queryset, intent)

        # If keyword filtering wiped out all results, progressively relax:
        # drop keywords first, then price bounds, so we almost always return
        # *something* useful rather than an empty context.
        if not queryset.exists() and intent.keywords:
            relaxed = Product.objects.filter(is_active=True).select_related("category", "brand")
            relaxed_intent = SearchIntent(
                category=intent.category, brand=intent.brand,
                max_price=intent.max_price, min_price=intent.min_price,
                sort_by_price_asc=intent.sort_by_price_asc,
                sort_by_rating=intent.sort_by_rating,
                in_stock_only=intent.in_stock_only,
            )
            queryset = self._apply_filters(relaxed, relaxed_intent)

        if not queryset.exists():
            # Last resort: just surface popular/top-rated active products so
            # the assistant can still say something grounded and useful.
            queryset = Product.objects.filter(is_active=True).select_related(
                "category", "brand"
            ).order_by("-rating")

        return list(queryset[:limit])

    def search_by_names(self, names: list[str], limit: int = 6) -> list[Product]:
        """Direct lookup used for 'tell me about X' / comparison-style follow-ups."""
        if not names:
            return []
        q = Q()
        for name in names:
            q |= Q(name__icontains=name) | Q(slug__icontains=name.replace(" ", "-"))
        return list(
            Product.objects.filter(q, is_active=True).select_related("category", "brand")[:limit]
        )

    # ------------------------------------------------------------------ #
    # Internals
    # ------------------------------------------------------------------ #
    def _apply_filters(self, queryset, intent: SearchIntent):
        if intent.category:
            queryset = queryset.filter(category__name__iexact=intent.category)
        if intent.brand:
            queryset = queryset.filter(brand__name__iexact=intent.brand)
        if intent.max_price is not None:
            queryset = queryset.filter(
                Q(discount_price__lte=intent.max_price) |
                (Q(discount_price__isnull=True) & Q(price__lte=intent.max_price))
            )
        if intent.min_price is not None:
            queryset = queryset.filter(price__gte=intent.min_price)
        if intent.in_stock_only:
            queryset = queryset.filter(stock_quantity__gt=0)

        if intent.keywords:
            keyword_q = Q()
            for kw in intent.keywords:
                keyword_q |= (
                    Q(name__icontains=kw) | Q(description__icontains=kw) |
                    Q(tags__icontains=kw) | Q(category__name__icontains=kw) |
                    Q(brand__name__icontains=kw)
                )
            queryset = queryset.filter(keyword_q)

        if intent.sort_by_price_asc:
            queryset = queryset.annotate(
                sort_price=F("discount_price")
            ).order_by("price")
        elif intent.sort_by_rating:
            queryset = queryset.order_by("-rating", "-review_count")
        else:
            queryset = queryset.order_by("-rating")

        return queryset.distinct()

    def _parse_intent(self, message: str) -> SearchIntent:
        text = message.lower()
        intent = SearchIntent()

        intent.category = self._match_category(text)
        intent.brand = self._match_brand(text)

        # Price bounds: "under $1000", "below 500", "less than 800"
        under_match = re.search(r"(?:under|below|less than|cheaper than|up to)\s*\$?\s?(\d[\d,]*\.?\d*)", text)
        if under_match:
            intent.max_price = float(under_match.group(1).replace(",", ""))

        over_match = re.search(r"(?:over|above|more than|starting at)\s*\$?\s?(\d[\d,]*\.?\d*)", text)
        if over_match:
            intent.min_price = float(over_match.group(1).replace(",", ""))

        # Range: "between $500 and $1000"
        range_match = re.search(
            r"between\s*\$?\s?(\d[\d,]*\.?\d*)\s*(?:and|-)\s*\$?\s?(\d[\d,]*\.?\d*)", text
        )
        if range_match:
            intent.min_price = float(range_match.group(1).replace(",", ""))
            intent.max_price = float(range_match.group(2).replace(",", ""))

        if any(word in text for word in BUDGET_SORT_HINTS):
            intent.sort_by_price_asc = True
        if any(word in text for word in RATING_SORT_HINTS) or any(word in text for word in PREMIUM_SORT_HINTS):
            intent.sort_by_rating = True

        if "in stock" in text or "available" in text:
            intent.in_stock_only = True

        intent.keywords = self._extract_keywords(text, intent)
        return intent

    def _extract_keywords(self, text: str, intent: SearchIntent) -> list[str]:
        # Strip out already-captured category/brand terms and stopwords,
        # keep the rest as free-text keywords (product names, adjectives
        # like "gaming", "wireless", "waterproof", etc.)
        words = re.findall(r"[a-zA-Z][a-zA-Z0-9+]{2,}", text)
        keywords = []
        for w in words:
            lw = w.lower()
            if lw in STOPWORDS:
                continue
            if intent.category and lw in intent.category.lower():
                continue
            if intent.brand and lw in intent.brand.lower():
                continue
            keywords.append(lw)
        # Deduplicate, preserve order, cap length to avoid pathological queries
        seen = set()
        deduped = []
        for kw in keywords:
            if kw not in seen:
                seen.add(kw)
                deduped.append(kw)
        return deduped[:8]

    def _match_category(self, text: str) -> Optional[str]:
        if self._category_names is None:
            self._category_names = list(Category.objects.values_list("name", flat=True))
        for name in self._category_names:
            singular = name.lower().rstrip("s")
            if name.lower() in text or singular in text:
                return name
        # A few common synonyms
        synonyms = {
            "phone": "Smartphones", "phones": "Smartphones", "smartphone": "Smartphones",
            "laptop": "Laptops", "notebook": "Laptops",
            "earbuds": "Headphones", "earphone": "Headphones", "headphone": "Headphones",
            "watch": "Smart Watches", "smartwatch": "Smart Watches",
            "camera": "Cameras",
            "mouse": "Accessories", "charger": "Accessories", "power bank": "Accessories",
        }
        for word, category in synonyms.items():
            if word in text:
                return category
        return None

    def _match_brand(self, text: str) -> Optional[str]:
        if self._brand_names is None:
            self._brand_names = list(Brand.objects.values_list("name", flat=True))
        for name in self._brand_names:
            if name.lower() in text:
                return name
        return None


product_search_service = ProductSearchService()
