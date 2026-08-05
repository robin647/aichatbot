import os, sys
proj_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if proj_root not in sys.path:
    sys.path.insert(0, proj_root)

os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings')
import django
django.setup()
from django.contrib.auth import get_user_model
from products.models import Product
from chat.models import ChatMessage, ChatSession

print('users=', get_user_model().objects.count())
print('products=', Product.objects.count())
print('chat_messages=', ChatMessage.objects.count())
print('chat_sessions=', ChatSession.objects.count())
