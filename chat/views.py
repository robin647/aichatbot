"""
Views for the chat interface.

Kept deliberately thin -- all business logic lives in chat/services/. Views
are only responsible for HTTP plumbing: parsing requests, calling the
conversation service, and shaping JSON responses.
"""
import json
import logging

from django.http import JsonResponse, HttpResponseBadRequest
from django.shortcuts import render, get_object_or_404
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_protect
from django.core.paginator import Paginator

from chat.models import ChatSession, ChatMessage
from chat.services.conversation import get_or_create_session, handle_user_message
from products.models import Product, Category

logger = logging.getLogger("chat")

SUGGESTED_QUESTIONS = [
    "Best laptop under $1000",
    "Recommend a smartphone",
    "Compare the Galaxy S25 Ultra and iPhone 16 Pro",
    "Cheapest smartwatch",
    "Gaming laptop with RTX graphics",
    "Best-rated headphones",
]


def chat_home(request):
    """Renders the full chat page with the product catalog sidebar."""
    session = get_or_create_session(request.session)
    history = session.message_set.all().order_by("created_at")

    # Resolve referenced product slugs for each assistant message so the
    # template can render product cards on initial page load too.
    all_slugs = set()
    for m in history:
        all_slugs.update(m.referenced_products or [])
    products_by_slug = {
        p.slug: p for p in Product.objects.filter(slug__in=all_slugs).select_related("category", "brand")
    }

    history_payload = []
    for m in history:
        history_payload.append({
            "role": m.role,
            "content": m.content,
            "created_at": m.created_at.isoformat(),
            "products": [products_by_slug[s] for s in (m.referenced_products or []) if s in products_by_slug],
        })

    categories = Category.objects.all()

    context = {
        "session_id": session.id,
        "history": history_payload,
        "suggested_questions": SUGGESTED_QUESTIONS,
        "categories": categories,
        "product_count": Product.objects.filter(is_active=True).count(),
    }
    return render(request, "chat/index.html", context)


@require_http_methods(["POST"])
@csrf_protect
def send_message(request):
    """AJAX endpoint: accepts {"message": "..."} and returns the AI's reply as JSON."""
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return HttpResponseBadRequest(json.dumps({"error": "Invalid request body."}), content_type="application/json")

    message = (payload.get("message") or "").strip()
    if not message:
        return JsonResponse({"error": "Message cannot be empty."}, status=400)
    if len(message) > 2000:
        return JsonResponse({"error": "Message is too long."}, status=400)

    session = get_or_create_session(request.session)
    result = handle_user_message(session, message)

    products_payload = [_serialize_product(p) for p in result.products]

    return JsonResponse({
        "reply": result.reply_text,
        "products": products_payload,
        "was_error": result.was_error,
        "latency_ms": result.latency_ms,
    })


@require_http_methods(["POST"])
@csrf_protect
def clear_chat(request):
    """Deletes the current session's chat history (used by 'New chat')."""
    session = get_or_create_session(request.session)
    session.message_set.all().delete()
    return JsonResponse({"status": "ok"})


def product_detail(request, slug):
    product = get_object_or_404(Product.objects.select_related("category", "brand"), slug=slug, is_active=True)
    related = Product.objects.filter(
        category=product.category, is_active=True
    ).exclude(pk=product.pk).order_by("-rating")[:4]
    return render(request, "chat/product_detail.html", {"product": product, "related": related})


def product_catalog(request):
    """Simple browsable catalog page (nice-to-have alongside the chatbot)."""
    products = Product.objects.filter(is_active=True).select_related("category", "brand").order_by("-rating")

    category_slug = request.GET.get("category")
    if category_slug:
        products = products.filter(category__slug=category_slug)

    query = request.GET.get("q")
    if query:
        products = products.filter(name__icontains=query)

    paginator = Paginator(products, 12)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(request, "chat/catalog.html", {
        "page_obj": page_obj,
        "categories": Category.objects.all(),
        "active_category": category_slug,
        "query": query or "",
    })


def _serialize_product(product: Product) -> dict:
    return {
        "name": product.name,
        "slug": product.slug,
        "brand": product.brand.name,
        "category": product.category.name,
        "price": float(product.price),
        "discount_price": float(product.discount_price) if product.discount_price else None,
        "effective_price": float(product.effective_price),
        "discount_percent": product.discount_percent,
        "rating": float(product.rating),
        "review_count": product.review_count,
        "stock_quantity": product.stock_quantity,
        "in_stock": product.in_stock,
        "stock_label": product.stock_label,
        "image_url": product.image_url,
        "description": product.description,
        "url": product.get_absolute_url(),
    }
