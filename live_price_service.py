try:
    from ddgs import DDGS
except ImportError:
    from duckduckgo_search import DDGS
from typing import List, Dict
from concurrent.futures import ThreadPoolExecutor, as_completed
import re

BLOCKED_DOMAINS = [
    'baidu.com', 'wikipedia.org', 'wikihow.com', 'quora.com',
    'reddit.com', 'youtube.com', 'facebook.com', 'twitter.com',
    'instagram.com', 'zhidao', 'answers.yahoo', 'stackexchange.com',
    'pinterest.com', 'indiamart.com/proddetail',
]

def extract_product_query(user_query: str) -> str:
    """Strip conversational phrases to get the core product search term."""
    q = user_query.strip()
    patterns = [
        r"^(?:i\s+)?(?:need|want|am looking for|'m looking for|would like)\s+(?:a |an |the |some )?",
        r"^(?:please\s+)?(?:find|show|suggest|recommend|get|search for)\s+(?:me\s+)?(?:a |an |the |some )?",
        r"^(?:looking for|help me (?:find|get))\s+(?:a |an |the |some )?",
        r"^can you (?:find|show|suggest|recommend)\s+(?:me\s+)?(?:a |an |the |some )?",
        r"^what(?:'s|\s+is|\s+are)\s+(?:the\s+)?(?:best\s+)?",
        r"^(?:show me|give me|get me)\s+(?:a |an |the |some )?",
    ]
    for pattern in patterns:
        new_q = re.sub(pattern, '', q, flags=re.I, count=1)
        if new_q and new_q != q:
            q = new_q
            break
    return q.strip().rstrip('?.!') or user_query.strip()

def is_product_url(url: str) -> bool:
    url_lower = url.lower()
    return not any(d in url_lower for d in BLOCKED_DOMAINS)

CATEGORY_EMOJIS = {
    'lamp': '💡', 'light': '💡', 'bulb': '💡',
    'chair': '🪑', 'sofa': '🛋️', 'couch': '🛋️',
    'table': '🪞', 'desk': '🖥️', 'bed': '🛏️',
    'fan': '💨', 'ac': '❄️', 'air conditioner': '❄️', 'cooler': '❄️',
    'refrigerator': '🧊', 'fridge': '🧊',
    'washing machine': '🫧', 'washer': '🫧',
    'tv': '📺', 'television': '📺', 'monitor': '🖥️',
    'phone': '📱', 'mobile': '📱', 'smartphone': '📱', 'iphone': '📱',
    'laptop': '💻', 'macbook': '💻', 'notebook': '💻',
    'tablet': '📱', 'ipad': '📱',
    'headphone': '🎧', 'earphone': '🎧', 'earbud': '🎧', 'speaker': '🔊',
    'watch': '⌚', 'smartwatch': '⌚',
    'camera': '📷', 'dslr': '📷',
    'keyboard': '⌨️', 'mouse': '🖱️', 'printer': '🖨️', 'router': '📡',
    'bag': '👜', 'backpack': '🎒', 'shoe': '👟', 'sneaker': '👟',
    'book': '📚', 'cycle': '🚲', 'bicycle': '🚲',
    'microwave': '📦', 'oven': '🍳',
    'gym': '🏋️', 'fitness': '💪', 'treadmill': '🏃',
}

def get_emoji_for_product(name: str, query: str) -> str:
    text = (name + ' ' + query).lower()
    for keyword, emoji in CATEGORY_EMOJIS.items():
        if keyword in text:
            return emoji
    return '🛍️'

def extract_price(text: str) -> str:
    patterns = [
        r'₹\s*[\d,]+(?:\.\d+)?',
        r'Rs\.?\s*[\d,]+(?:\.\d+)?',
        r'INR\s*[\d,]+',
        r'[\d,]+\s*(?:INR|rupees)',
        r'price[:\s]+(?:₹|Rs\.?)\s*[\d,]+',
        r'(?:₹|Rs\.?)\s*[\d,]+\s*(?:only|/-)',
    ]
    best = ''
    for p in patterns:
        m = re.search(p, text, re.I)
        if m:
            val = m.group(0).strip()
            # Prefer longer / more specific price strings
            if len(val) > len(best):
                best = val
    return best

def extract_rating(text: str) -> float:
    """Extract star rating from product text (returns 0.0 if not found)."""
    patterns = [
        r'(\d+\.?\d*)\s*out\s*of\s*5',
        r'(\d+\.?\d*)\s*/\s*5',
        r'rated?\s+(\d+\.?\d*)\s*stars?',
        r'(\d+\.?\d*)\s*stars?\s*rating',
        r'(\d+\.?\d*)\s*\u2605',
    ]
    for p in patterns:
        m = re.search(p, text, re.I)
        if m:
            try:
                v = float(m.group(1))
                if 1.0 <= v <= 5.0:
                    return round(v, 1)
            except Exception:
                pass
    return 0.0


def extract_features(title: str, snippet: str) -> List[str]:
    """Extract key product specs/features from title and snippet."""
    base_tags = extract_tags(title, snippet)
    text = (title + ' ' + snippet).lower()
    extras = []

    m = re.search(r'(\d+)\s*gb\s*(?:ram|memory)', text)
    if m: extras.append(m.group(1) + 'GB RAM')

    m = re.search(r'(\d+)\s*gb\s*(?:storage|rom|internal)', text)
    if m: extras.append(m.group(1) + 'GB Storage')

    m = re.search(r'(\d{2,3})\s*mp', text)
    if m: extras.append(m.group(1) + 'MP Camera')

    m = re.search(r'(\d{4,5})\s*mah', text)
    if m: extras.append(m.group(1) + 'mAh')

    m = re.search(r'(\d+\.?\d*)\s*["\u2033]?\s*(?:inch|display|screen)', text)
    if m: extras.append(m.group(1) + '" Display')

    # General / lifestyle features
    general = [
        ('Adjustable', r'adjustabl'), ('Ergonomic', r'ergonomic'),
        ('Foldable', r'foldabl'), ('Lightweight', r'light\s*weight|lightweight'),
        ('Waterproof', r'waterproof|water.?resist'), ('Stainless Steel', r'stainless'),
        ('Memory Foam', r'memory.?foam'), ('Lumbar Support', r'lumbar'),
        ('Mesh', r'\bmesh\b'), ('Breathable', r'breathabl'),
        ('USB Charging', r'usb.?charg'), ('Quick Dry', r'quick.?dry'),
        ('Antimicrobial', r'antimicrobial|anti.?bacterial'),
        ('Noise Cancelling', r'noise.?cancel'), ('Swivel', r'swivel'),
    ]
    for label, pat in general:
        if re.search(pat, text) and label not in extras:
            extras.append(label)

    combined = list(dict.fromkeys(extras + base_tags))
    return combined[:5]


def parse_price_int(pl: str) -> int:
    """Parse a price label string like '₹19,999' into integer 19999."""
    if not pl:
        return 0
    nums = re.findall(r'\d+', pl.replace(',', ''))
    if nums:
        try:
            return int(nums[0])
        except Exception:
            pass
    return 0


def extract_tags(title: str, snippet: str) -> List[str]:
    text = (title + ' ' + snippet).lower()
    tag_patterns = [
        ('5G', r'\b5g\b'), ('4K', r'\b4k\b'), ('OLED', r'\boled\b'),
        ('AMOLED', r'\bamoled\b'), ('LED', r'\bled\b'), ('Smart', r'\bsmart\b'),
        ('Wireless', r'\bwireless\b'), ('Bluetooth', r'\bbluetooth\b'),
        ('USB-C', r'usb.?c'), ('Fast Charging', r'fast.?charg'),
        ('HD', r'\bhd\b'), ('AI', r'\bai\b'),
        ('Voice Control', r'voice.?control'), ('Energy Star', r'energy.?star'),
        ('Waterproof', r'waterproof|ipx'), ('Foldable', r'foldable'),
    ]
    tags = []
    for tag, pattern in tag_patterns:
        if re.search(pattern, text) and tag not in tags:
            tags.append(tag)
        if len(tags) >= 4:
            break
    return tags

def get_source_label(url: str) -> str:
    if 'amazon.in' in url or 'amazon.com' in url:
        return 'Amazon'
    elif 'flipkart.com' in url:
        return 'Flipkart'
    elif 'croma.com' in url:
        return 'Croma'
    elif 'reliancedigital' in url:
        return 'Reliance Digital'
    elif 'myntra.com' in url:
        return 'Myntra'
    elif 'meesho.com' in url:
        return 'Meesho'
    elif 'snapdeal.com' in url:
        return 'Snapdeal'
    elif 'tatacliq.com' in url:
        return 'Tata CLiQ'
    elif 'nykaa.com' in url:
        return 'Nykaa'
    elif 'jiomart.com' in url:
        return 'JioMart'
    elif 'ajio.com' in url:
        return 'AJIO'
    elif 'paytmmall.com' in url:
        return 'Paytm Mall'
    elif 'shopclues.com' in url:
        return 'ShopClues'
    return 'Web'

def _fetch_one(search_query: str, query_words: List[str], max_per_query: int) -> List[Dict]:
    """Run a single DDG text search in its own DDGS context (thread-safe)."""
    raw_results = []
    try:
        with DDGS() as ddgs:
            for r in ddgs.text(search_query, max_results=max_per_query):
                url = r.get('href', '')
                if not url or not is_product_url(url):
                    continue
                title = r.get('title', '')
                snippet = r.get('body', '')
                combined = (title + ' ' + snippet).lower()
                if query_words and not any(w in combined for w in query_words):
                    continue
                pl = extract_price(snippet) or extract_price(title)
                raw_results.append({
                    'url': url,
                    'name': title,
                    'snippet': snippet,
                    'pl': pl,
                    'price': parse_price_int(pl),
                    'source': get_source_label(url),
                    'tags': extract_tags(title, snippet),
                    'features': extract_features(title, snippet),
                    'rating': extract_rating(snippet),
                })
    except Exception as e:
        print(f"Search failed for '{search_query}': {e}")
    return raw_results


def search_products(query: str, max_results: int = 60) -> List[Dict]:
    """
    Search any product from web using DuckDuckGo.
    Runs all site queries in parallel for fast results.
    """
    clean_query = extract_product_query(query)
    print(f"Search query: '{query}' -> '{clean_query}'".encode('utf-8', errors='replace').decode('ascii', errors='replace'))

    query_words = [w for w in clean_query.lower().split() if len(w) > 3]

    # Use "price" keyword so DDG returns product pages (with prices) not category pages
    priority_sites = ['amazon.in', 'flipkart.com', 'croma.com', 'reliancedigital.in', 'tatacliq.com']
    other_sites = ['meesho.com', 'myntra.com', 'snapdeal.com', 'nykaa.com']
    search_queries = [f"{clean_query} price site:{site}" for site in priority_sites]
    search_queries += [f"{clean_query} site:{site}" for site in other_sites]
    search_queries.append(f"{clean_query} price \u20b9 buy online India")
    search_queries.append(f"best {clean_query} India price review specifications")

    # Fetch images and text results in parallel
    image_pool = []
    all_raw = []

    def fetch_images():
        queries = [
            f"{clean_query} product white background",
            f"{clean_query} product",
            clean_query,
        ]
        for q in queries:
            try:
                with DDGS() as ddgs:
                    results = list(ddgs.images(q, max_results=80, safesearch='off'))
                    if results:
                        print(f"Image search OK: {len(results)} images for '{q}'")
                        return results
            except Exception as e:
                print(f"Image search failed for '{q}': {e}")
        return []

    with ThreadPoolExecutor(max_workers=3) as executor:
        img_future = executor.submit(fetch_images)
        text_futures = {executor.submit(_fetch_one, sq, query_words, 10): sq for sq in search_queries}

        for future in as_completed(text_futures):
            all_raw.extend(future.result())

        image_pool = img_future.result()

    # Deduplicate by URL and build product list
    seen_urls = set()
    products = []
    for r in all_raw:
        if len(products) >= max_results:
            break
        url = r['url']
        if url in seen_urls:
            continue
        seen_urls.add(url)

        title = r['name']
        snippet = r['snippet']

        # Match image
        image_url = ''
        title_words = [w for w in title.lower().split() if len(w) > 3][:4]
        for i, img in enumerate(image_pool):
            if any(w in img.get('title', '').lower() for w in title_words):
                image_url = img.get('image', '')
                image_pool.pop(i)
                break
        if not image_url and image_pool:
            image_url = image_pool.pop(0).get('image', '')

        products.append({
            'id': len(products) + 1,
            'name': title,
            'pl': r['pl'],
            'price': r['price'],
            'url': url,
            'image': image_url,
            'emoji': get_emoji_for_product(title, clean_query),
            'snippet': snippet[:250],
            'source': r['source'],
            'tags': r['tags'],
            'features': r['features'],
            'rating': r['rating'],
            'why': snippet[:180] + ('...' if len(snippet) > 180 else ''),
            'tradeoffs': '',
            'cam': 0,
            'bat': 0,
        })

    print(f"Total products found: {len(products)}", flush=True)
    return products


# Synonym map: expands a keyword to related terms that appear in product titles
_KEYWORD_SYNONYMS: Dict[str, List[str]] = {
    'office':     ['office', 'work', 'professional', 'executive', 'study', 'ergonomic'],
    'gaming':     ['gaming', 'game', 'rgb', 'gamer', 'esport', 'mechanical'],
    'home':       ['home', 'household', 'domestic', 'living'],
    'travel':     ['travel', 'portable', 'lightweight', 'foldable', 'compact'],
    'wireless':   ['wireless', 'bluetooth', 'cordless', 'wifi'],
    'waterproof': ['waterproof', 'water resistant', 'ip68', 'ipx', 'splash proof'],
    'insulated':  ['insulated', 'vacuum', 'thermal', 'double wall', 'hot cold'],
    'steel':      ['stainless', 'steel', 'metal'],
    'sports':     ['sports', 'gym', 'fitness', 'outdoor', 'active'],
    'ergonomic':  ['ergonomic', 'lumbar', 'mesh', 'back support', 'adjustable'],
    'adjustable': ['adjustable', 'height', 'tilt', 'reclin'],
    'inverter':   ['inverter', 'energy saving', 'variable speed'],
    'running':    ['running', 'jogging', 'marathon', 'trail'],
    'smart':      ['smart', 'android', 'ios', 'app', 'wifi', 'connected'],
    'lightweight': ['lightweight', 'light weight', 'slim', 'thin', 'ultrabook'],
    'premium':    ['premium', 'luxury', 'professional', 'high end', 'flagship'],
    'budget':     ['budget', 'affordable', 'value', 'economy', 'basic'],
}


def filter_by_requirements(products: List[Dict], query: str) -> List[Dict]:
    """
    Filter and rank products strictly by what the user asked for in chat.
    - Extracts budget and filters products exceeding it
    - Expands keywords with synonyms for better matching
    - Returns only products that match at least one requirement (when enough exist)
    """
    query_lower = query.lower()

    # Extract max budget
    budget_max = None
    budget_patterns = [
        r'under\s*(?:rs\.?|₹|inr)?\s*([\d,]+)',
        r'(?:rs\.?|₹|inr)\s*([\d,]+)\s*(?:or less|max|budget)',
        r'(?:below|less than|within|max)\s*(?:rs\.?|₹|inr)?\s*([\d,]+)',
        r'budget\s*(?:is|of|around)?\s*(?:rs\.?|₹|inr)?\s*([\d,]+)',
        r'([\d,]+)\s*(?:rs|₹|rupees)',
    ]
    for pat in budget_patterns:
        m = re.search(pat, query_lower)
        if m:
            try:
                budget_max = int(m.group(1).replace(',', ''))
            except Exception:
                pass
            break

    # Extract meaningful keywords from query
    stopwords = {
        'need', 'want', 'find', 'show', 'get', 'looking', 'for', 'the', 'a',
        'an', 'some', 'me', 'my', 'i', 'can', 'you', 'please', 'help', 'with',
        'and', 'or', 'is', 'are', 'best', 'good', 'nice', 'buy', 'purchase',
        'online', 'india', 'price', 'product', 'item', 'around', 'rupees',
        'budget', 'use', 'used', 'using', 'office', 'home', 'have', 'give',
    }
    base_words = [w for w in re.findall(r'\b\w+\b', query_lower)
                  if len(w) > 2 and w not in stopwords]

    # Expand each keyword with its synonyms
    expanded = set(base_words)
    for w in base_words:
        if w in _KEYWORD_SYNONYMS:
            expanded.update(_KEYWORD_SYNONYMS[w])

    scored = []
    for p in products:
        combined = (p['name'] + ' ' + p.get('snippet', '')).lower()

        # Budget hard filter
        if budget_max and p.get('pl'):
            nums = re.findall(r'\d+', p['pl'].replace(',', ''))
            if nums:
                try:
                    if int(nums[0]) > budget_max:
                        continue
                except Exception:
                    pass

        # Relevance score: how many expanded keywords appear in the product
        score = sum(1 for w in expanded if w in combined)
        scored.append((score, p))

    scored.sort(key=lambda x: -x[0])

    # Return only matching products (score > 0) when there are enough of them
    matched = [(s, p) for s, p in scored if s > 0]
    if len(matched) >= 5:
        return [p for _, p in matched]

    # Fallback: return all (budget-filtered, relevance-sorted)
    return [p for _, p in scored]


# Backwards-compatible alias
def get_live_price(query: str) -> List[Dict]:
    return search_products(query, max_results=3)
