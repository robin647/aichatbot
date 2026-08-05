# AI Shop — AI-Powered E-commerce Chatbot

A production-quality Django web application featuring an AI shopping assistant ("Aria") that
answers customer questions grounded in a real product catalog, powered by the **Groq API**.

## Tech Stack

- **Backend:** Django 5 (Python)
- **Database:** SQLite
- **AI:** Groq API (`llama-3.3-70b-versatile` by default)
- **Frontend:** Django Templates + Bootstrap 5 + vanilla JavaScript (no React/Vue/Next.js)

## Features

- Natural-language shopping assistant grounded strictly in your product database (no hallucinated
  products, prices, or specs)
- Smart product retrieval — only relevant products are pulled from the DB and sent to the AI,
  never the whole catalog
- Multi-turn conversation memory (follow-up questions like "which one is cheaper?" work naturally)
- Rich product cards rendered inline in the chat
- Premium, fully responsive glassmorphic chat UI with typing indicator, auto-resize input,
  suggested questions, copy-to-clipboard, new/clear chat
- Standalone browsable product catalog + product detail pages
- Polished Django admin for managing Products, Categories, Brands, and Chat Logs
- Graceful error handling for missing/invalid API keys, timeouts, network failures, and empty
  results
- Basic prompt-injection guarding and input sanitization

## Project Structure

```
ecommerce_chatbot/
├── config/                 # Django project settings, root URLs
├── products/                # Catalog app: models, admin, seed command, search service
│   ├── management/commands/seed_data.py
│   ├── services/search.py   # Smart product retrieval logic
│   ├── models.py
│   └── admin.py
├── chat/                    # Chat app: views, models, AI services
│   ├── services/
│   │   ├── conversation.py  # Orchestrates the full chat pipeline
│   │   ├── groq_client.py   # Groq API wrapper
│   │   ├── prompt_builder.py
│   │   └── security.py      # Input sanitization / prompt-injection heuristics
│   ├── models.py            # ChatSession, ChatMessage
│   └── views.py
├── templates/
├── static/
│   ├── css/style.css
│   └── js/chat.js
├── requirements.txt
├── .env.example
└── manage.py
```

## Setup

1. **Clone/extract the project and create a virtual environment:**

   ```bash
   python -m venv venv
   source venv/bin/activate   # Windows: venv\Scripts\activate
   ```

2. **Install dependencies:**

   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment variables:**

   ```bash
   cp .env.example .env
   ```

   Then edit `.env` and set `GROQ_API_KEY` to a valid key from
   [console.groq.com/keys](https://console.groq.com/keys). The app will still run without a key,
   but the chatbot will show a friendly "not configured" message instead of AI replies.

4. **Run migrations and seed demo data:**

   ```bash
   python manage.py migrate
   python manage.py seed_data
   ```

5. **(Optional) Create an admin superuser:**

   ```bash
   python manage.py createsuperuser
   ```

6. **Run the development server:**

   ```bash
   python manage.py runserver
   ```

7. Visit:
   - Chat assistant: <http://127.0.0.1:8000/>
   - Product catalog: <http://127.0.0.1:8000/catalog/>
   - Admin panel: <http://127.0.0.1:8000/admin/>

## How the AI Grounding Works

1. The user's message is sanitized (`chat/services/security.py`) and checked for prompt-injection
   patterns.
2. `products/services/search.py` parses the message for category, brand, price range, and keyword
   signals, then queries the database for only the relevant products (capped at
   `MAX_PRODUCTS_IN_PROMPT`).
3. `chat/services/prompt_builder.py` serializes those products into a compact JSON block inside a
   strict system prompt that forbids inventing products/prices/stock and requires the model to
   flag which real products it referenced.
4. `chat/services/groq_client.py` sends the conversation (system prompt + trimmed history + new
   message) to the Groq chat completions endpoint.
5. `chat/services/conversation.py` parses the model's `RECOMMENDED_PRODUCTS: [...]` marker back
   into real `Product` rows so the frontend can render accurate product cards, then persists the
   full turn to `ChatMessage` for history and the admin "Chat Logs" view.

## Customizing the Catalog

Edit `products/management/commands/seed_data.py` and re-run:

```bash
python manage.py seed_data
```

(this clears and repopulates the catalog — remove the products/categories you don't want).
Product images use [picsum.photos](https://picsum.photos) placeholder URLs seeded per product;
swap `image_url` for real product photography in production.

## Notes on Groq Models

If `GROQ_MODEL` in `.env` becomes deprecated, check
[console.groq.com/docs/models](https://console.groq.com/docs/models) for the current list of
supported model names and update your `.env` accordingly.
