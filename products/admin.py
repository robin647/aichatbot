from django.contrib import admin
from django.utils.html import format_html
from .models import Category, Brand, Product

admin.site.site_header = "AI Shop Admin"
admin.site.site_title = "AI Shop Admin"
admin.site.index_title = "Store Management Dashboard"


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "icon", "product_count")
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name",)

    def product_count(self, obj):
        return obj.products.count()
    product_count.short_description = "Products"


@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "product_count")
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name",)

    def product_count(self, obj):
        return obj.products.count()
    product_count.short_description = "Products"


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        "thumbnail", "name", "brand", "category", "price_display",
        "stock_quantity", "rating", "is_active",
    )
    list_filter = ("category", "brand", "is_active")
    search_fields = ("name", "brand__name", "category__name", "tags", "description")
    prepopulated_fields = {"slug": ("name",)}
    list_editable = ("stock_quantity", "is_active")
    readonly_fields = ("created_at", "updated_at", "image_preview")

    fieldsets = (
        ("Basic Info", {
            "fields": ("name", "slug", "category", "brand", "is_active")
        }),
        ("Pricing", {
            "fields": ("price", "discount_price")
        }),
        ("Content", {
            "fields": ("description", "specifications", "tags")
        }),
        ("Inventory & Ratings", {
            "fields": ("stock_quantity", "rating", "review_count")
        }),
        ("Media", {
            "fields": ("image_url", "image_preview")
        }),
        ("Timestamps", {
            "fields": ("created_at", "updated_at"),
            "classes": ("collapse",),
        }),
    )

    def price_display(self, obj):
        if obj.discount_price:
            return format_html(
                '<span style="text-decoration:line-through;color:#999;">${}</span> '
                '<strong style="color:#e63946;">${}</strong>',
                obj.price, obj.discount_price,
            )
        return f"${obj.price}"
    price_display.short_description = "Price"

    def thumbnail(self, obj):
        if obj.image_url:
            return format_html(
                '<img src="{}" style="width:40px;height:40px;object-fit:cover;border-radius:6px;" />',
                obj.image_url,
            )
        return "—"
    thumbnail.short_description = ""

    def image_preview(self, obj):
        if obj.image_url:
            return format_html(
                '<img src="{}" style="max-width:220px;border-radius:10px;" />', obj.image_url
            )
        return "No image"
    image_preview.short_description = "Preview"
