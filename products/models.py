"""
Product catalog models.

Kept intentionally normalized (Category, Brand as separate tables) so the
Django admin and the AI product-search service both have clean, indexed
fields to filter and sort on.
"""
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.urls import reverse


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=110, unique=True)
    icon = models.CharField(
        max_length=50,
        default="bi-grid",
        help_text="Bootstrap Icon class, e.g. 'bi-laptop'",
    )

    class Meta:
        verbose_name_plural = "Categories"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Brand(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=110, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Product(models.Model):
    name = models.CharField(max_length=200, db_index=True)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    category = models.ForeignKey(
        Category, on_delete=models.CASCADE, related_name="products"
    )
    brand = models.ForeignKey(
        Brand, on_delete=models.CASCADE, related_name="products"
    )

    price = models.DecimalField(max_digits=10, decimal_places=2)
    discount_price = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True,
        help_text="Optional sale price. Must be lower than price.",
    )

    description = models.TextField(help_text="Realistic, customer-facing product description.")
    specifications = models.JSONField(
        default=dict, blank=True,
        help_text="Key/value technical specs, e.g. {'RAM': '16GB', 'Storage': '512GB SSD'}",
    )

    stock_quantity = models.PositiveIntegerField(default=0)
    rating = models.DecimalField(
        max_digits=2, decimal_places=1, default=0,
        validators=[MinValueValidator(0), MaxValueValidator(5)],
        help_text="Average customer rating out of 5.",
    )
    review_count = models.PositiveIntegerField(default=0)

    image_url = models.URLField(
        max_length=500, blank=True,
        help_text="Hosted product image URL (external CDN / placeholder service).",
    )
    tags = models.CharField(
        max_length=300, blank=True,
        help_text="Comma-separated keywords, e.g. 'gaming, lightweight, best-seller'",
    )

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["category", "brand"]),
            models.Index(fields=["price"]),
            models.Index(fields=["rating"]),
        ]

    def __str__(self):
        return f"{self.brand.name} {self.name}"

    def save(self, *args, **kwargs):
        if not self.slug:
            from django.utils.text import slugify
            base_slug = slugify(f"{self.brand.name}-{self.name}")
            slug = base_slug
            counter = 1
            while Product.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                counter += 1
                slug = f"{base_slug}-{counter}"
            self.slug = slug
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("chat:product_detail", kwargs={"slug": self.slug})

    @property
    def effective_price(self):
        """The price the customer actually pays."""
        return self.discount_price if self.discount_price else self.price

    @property
    def discount_percent(self):
        if self.discount_price and self.price:
            return round((1 - (self.discount_price / self.price)) * 100)
        return 0

    @property
    def in_stock(self):
        return self.stock_quantity > 0

    @property
    def stock_label(self):
        if self.stock_quantity <= 0:
            return "Out of stock"
        if self.stock_quantity <= 5:
            return f"Only {self.stock_quantity} left"
        return "In stock"

    def to_ai_context(self) -> dict:
        """
        Compact, structured representation of this product used when building
        the prompt sent to Groq. Keeping this separate from __str__ / admin
        display means we control exactly what the AI is told, and can never
        leak fields we don't want (internal ids, timestamps, etc.).
        """
        return {
            "name": self.name,
            "brand": self.brand.name,
            "category": self.category.name,
            "price": float(self.price),
            "discount_price": float(self.discount_price) if self.discount_price else None,
            "effective_price": float(self.effective_price),
            "rating": float(self.rating),
            "review_count": self.review_count,
            "stock_quantity": self.stock_quantity,
            "in_stock": self.in_stock,
            "description": self.description,
            "specifications": self.specifications,
            "tags": self.tags,
        }
