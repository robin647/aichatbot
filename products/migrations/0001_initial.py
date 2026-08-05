import django.core.validators
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="Brand",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=100, unique=True)),
                ("slug", models.SlugField(max_length=110, unique=True)),
            ],
            options={"ordering": ["name"]},
        ),
        migrations.CreateModel(
            name="Category",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=100, unique=True)),
                ("slug", models.SlugField(max_length=110, unique=True)),
                ("icon", models.CharField(default="bi-grid", help_text="Bootstrap Icon class, e.g. 'bi-laptop'", max_length=50)),
            ],
            options={"ordering": ["name"], "verbose_name_plural": "Categories"},
        ),
        migrations.CreateModel(
            name="Product",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(db_index=True, max_length=200)),
                ("slug", models.SlugField(blank=True, max_length=220, unique=True)),
                ("price", models.DecimalField(decimal_places=2, max_digits=10)),
                ("discount_price", models.DecimalField(blank=True, decimal_places=2, help_text="Optional sale price. Must be lower than price.", max_digits=10, null=True)),
                ("description", models.TextField(help_text="Realistic, customer-facing product description.")),
                ("specifications", models.JSONField(blank=True, default=dict, help_text="Key/value technical specs, e.g. {'RAM': '16GB', 'Storage': '512GB SSD'}")),
                ("stock_quantity", models.PositiveIntegerField(default=0)),
                ("rating", models.DecimalField(decimal_places=1, default=0, max_digits=2, validators=[django.core.validators.MinValueValidator(0), django.core.validators.MaxValueValidator(5)])),
                ("review_count", models.PositiveIntegerField(default=0)),
                ("image_url", models.URLField(blank=True, help_text="Hosted product image URL (external CDN / placeholder service).", max_length=500)),
                ("tags", models.CharField(blank=True, help_text="Comma-separated keywords, e.g. 'gaming, lightweight, best-seller'", max_length=300)),
                ("is_active", models.BooleanField(default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("brand", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="products", to="products.brand")),
                ("category", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="products", to="products.category")),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.AddIndex(
            model_name="product",
            index=models.Index(fields=["category", "brand"], name="products_pr_categor_1a2b3c_idx"),
        ),
        migrations.AddIndex(
            model_name="product",
            index=models.Index(fields=["price"], name="products_pr_price_4d5e6f_idx"),
        ),
        migrations.AddIndex(
            model_name="product",
            index=models.Index(fields=["rating"], name="products_pr_rating_7g8h9i_idx"),
        ),
    ]
