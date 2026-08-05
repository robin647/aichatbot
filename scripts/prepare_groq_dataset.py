"""
Prepare Groq-friendly training JSONL dataset from raw conversation JSONL.

Usage (from project root):
    python scripts\prepare_groq_dataset.py \
        --input data\raw\demo_input.jsonl \
        --output-dir data\processed \
        --train-frac 0.8 --val-frac 0.1 --test-frac 0.1

Outputs (in output-dir):
 - cleaned_all.jsonl   : all cleaned prompt/completion pairs
 - train.jsonl, val.jsonl, test.jsonl : splits
 - stats.json          : summary counts

The script converts conversations into multiple prompt/completion pairs by pairing each user message with the following assistant reply and including up to `--context-window` previous turns as context.
It also performs light redaction for phone numbers, emails and common order-id patterns.

Designed as a drop-in demo. Replace the demo input file with your dataset (same JSONL shape) when ready.
"""

import argparse
import json
import os
import re
import random
from pathlib import Path
from collections import Counter


PHONE_RE = re.compile(r"(\+?\d[\d\-\s]{6,}\d)")
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
ORDER_RE = re.compile(r"(?i)(order\s*id[:#\-\s]*\w+|অর্ডার\s*(আইডি|id)[:#\-\s]*\w+)")

REDACTIONS = {
    'PHONE': '<REDACTED_PHONE>',
    'EMAIL': '<REDACTED_EMAIL>',
    'ORDER': '<REDACTED_ORDER_ID>'
}


def redact(text: str) -> str:
    if not isinstance(text, str):
        return text
    t = EMAIL_RE.sub(REDACTIONS['EMAIL'], text)
    t = ORDER_RE.sub(REDACTIONS['ORDER'], t)
    t = PHONE_RE.sub(REDACTIONS['PHONE'], t)
    return t


def normalize_entry(entry: dict):
    # Expected shapes seen in demo: keys id, language, category, messages (array of {role, content})
    out = {}
    out['id'] = entry.get('id')
    out['language'] = entry.get('language', '')
    out['category'] = entry.get('category', '')
    msgs = entry.get('messages') or []

    # Normalize messages to list of dicts with role and content
    norm_msgs = []
    for m in msgs:
        if isinstance(m, dict):
            role = m.get('role')
            content = m.get('content')
            if role and content:
                norm_msgs.append({'role': role.strip().lower(), 'content': redact(content.strip())})
        else:
            # fallback: treat as user text
            norm_msgs.append({'role': 'user', 'content': redact(str(m))})
    out['messages'] = norm_msgs
    return out


def convo_to_pairs(convo: dict, context_window: int = 3):
    """Convert conversation to list of (prompt, completion, meta) pairs.

    Strategy: For each assistant message, find the most recent preceding user message and use it
    as the user turn. Include up to context_window previous turns (user/assistant) as context.
    """
    msgs = convo.get('messages', [])
    pairs = []
    for i, m in enumerate(msgs):
        if m['role'] != 'assistant':
            continue
        # find previous user message index
        user_idx = None
        for j in range(i - 1, -1, -1):
            if msgs[j]['role'] == 'user':
                user_idx = j
                break
        if user_idx is None:
            # no user message found, skip
            continue

        # gather context: previous (context_window) turns before user_idx
        start = max(0, user_idx - context_window * 2)
        context_turns = msgs[start:user_idx]
        ctx_parts = []
        for t in context_turns:
            role = 'User' if t['role'] == 'user' else 'Assistant'
            ctx_parts.append(f"{role}: {t['content']}")

        # include the user message as the final user line
        user_text = msgs[user_idx]['content']

        # build prompt with metadata tags
        lang = convo.get('language', '')
        cat = convo.get('category', '')
        meta = []
        if lang:
            meta.append(f"lang={lang}")
        if cat:
            meta.append(f"cat={cat}")
        meta_str = "|".join(meta) if meta else ""

        if ctx_parts:
            prompt = f"{meta_str}\nContext:\n" + "\n".join(ctx_parts) + f"\nUser: {user_text}"
        else:
            prompt = f"{meta_str}\nUser: {user_text}"

        completion = m['content']
        pairs.append({'prompt': prompt.strip(), 'completion': completion.strip(), 'meta': {'id': convo.get('id')}})
    return pairs


def load_jsonl(path: Path):
    with path.open('r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError:
                # skip bad lines, but log minimal info
                print(f"Skipping invalid JSON line in {path}: {line[:80]}...")


def write_jsonl(path: Path, items):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8') as f:
        for it in items:
            f.write(json.dumps(it, ensure_ascii=False) + "\n")


def summarize(pairs):
    c = Counter()
    lang_counts = Counter()
    cat_counts = Counter()
    for p in pairs:
        c['total'] += 1
        meta = p.get('meta') or {}
        # try to extract lang and cat from prompt meta tag
        prompt = p.get('prompt','')
        if 'lang=' in prompt:
            m = re.search(r"lang=([^|\n]+)", prompt)
            if m:
                lang_counts[m.group(1)] += 1
        if 'cat=' in prompt:
            m = re.search(r"cat=([^|\n]+)", prompt)
            if m:
                cat_counts[m.group(1)] += 1
    return {'total_pairs': c['total'], 'by_language': dict(lang_counts), 'by_category': dict(cat_counts)}


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--input', default='data\\raw\\demo_input.jsonl', help='Raw input JSONL path')
    p.add_argument('--output-dir', default='data\\processed', help='Output folder')
    p.add_argument('--context-window', type=int, default=3, help='How many previous turns (per role) to include')
    p.add_argument('--train-frac', type=float, default=0.8)
    p.add_argument('--val-frac', type=float, default=0.1)
    p.add_argument('--test-frac', type=float, default=0.1)
    p.add_argument('--seed', type=int, default=42)
    args = p.parse_args()

    inp = Path(args.input)
    outdir = Path(args.output_dir)
    random.seed(args.seed)

    if not inp.exists():
        print(f"Input file not found: {inp}. Exiting.")
        return

    all_pairs = []

    for raw in load_jsonl(inp):
        norm = normalize_entry(raw)
        pairs = convo_to_pairs(norm, context_window=args.context_window)
        all_pairs.extend(pairs)

    # deduplicate by prompt+completion
    seen = set()
    uniq = []
    for p in all_pairs:
        key = (p['prompt'], p['completion'])
        if key in seen:
            continue
        seen.add(key)
        uniq.append(p)

    random.shuffle(uniq)

    n = len(uniq)
    n_train = int(n * args.train_frac)
    n_val = int(n * args.val_frac)
    n_test = n - n_train - n_val

    train = uniq[:n_train]
    val = uniq[n_train:n_train+n_val]
    test = uniq[n_train+n_val:]

    write_jsonl(outdir / 'cleaned_all.jsonl', uniq)
    write_jsonl(outdir / 'train.jsonl', train)
    write_jsonl(outdir / 'val.jsonl', val)
    write_jsonl(outdir / 'test.jsonl', test)

    stats = summarize(uniq)
    stats.update({'input_path': str(inp), 'total_conversations_processed': 'unknown'})
    write_jsonl(outdir / 'stats.json', [stats])

    print(f"Wrote {len(uniq)} cleaned pairs -> {outdir}\n  train: {len(train)}, val: {len(val)}, test: {len(test)}")


if __name__ == '__main__':
    main()
