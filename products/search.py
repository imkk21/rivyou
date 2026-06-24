import difflib
from django.db.models import Q
from .models import Product

KNOWN_CATEGORIES = ['smartphones', 'chargers', 'back covers']
KNOWN_TAGS = [
    '5g', 'android', 'battery', 'camera', 'fast-charging', 'mobile',
    'performance', 'screen', 'compact', 'compatible', 'durable',
    'efficient', 'portable', 'safe', 'grip', 'lightweight',
    'protection', 'shock-resistant', 'slim', 'stylish',
]

def _fuzzy_match(query, candidates, cutoff=0.7):
    matches = difflib.get_close_matches(query, candidates, n=1, cutoff=cutoff)
    return matches[0] if matches else None

def _normalize_query(query):
    return query.strip().lower()

def _category_matches(category, query):
    return query in category.lower()

def _count_matching_tags(tags, query):
    count = 0
    for tag in tags:
        if query in tag.lower():
            count += 1
    return count

def _tag_match_quality(tags, query):
    best = 0.0
    for tag in tags:
        tag_lower = tag.lower()
        if tag_lower == query:
            best = max(best, 0.20)
        elif query in tag_lower:
            best = max(best, 0.10)
    return best

def search_products(query, limit=20, category_filter=None):
    if not query:
        return [], 0

    normalized = _normalize_query(query)

    fuzzy_category = _fuzzy_match(normalized, KNOWN_CATEGORIES)
    fuzzy_tag = _fuzzy_match(normalized, KNOWN_TAGS)
    is_fuzzy = False

    base_qs = Product.objects.all()
    if category_filter:
        base_qs = base_qs.filter(category__iexact=category_filter)

    tier1_products = list(base_qs.filter(category__icontains=normalized))

    if not tier1_products and fuzzy_category and fuzzy_category != normalized:
        tier1_products = list(base_qs.filter(category__icontains=fuzzy_category))
        is_fuzzy = True

    tier1_ids = {p.id for p in tier1_products}

    tier1_results = []
    for product in tier1_products:
        search_term = fuzzy_category if is_fuzzy else normalized
        matching_tags = _count_matching_tags(product.tags, search_term)

        tag_bonus = min(matching_tags * 0.02, 0.10)
        score = round(0.90 + tag_bonus, 4)

        tier1_results.append({
            'product': product,
            'relevance_score': score,
            'rank_reason': f"Category match{' (fuzzy)' if is_fuzzy else ''}",
        })

    tier1_results.sort(key=lambda x: x['relevance_score'], reverse=True)

    search_term_t2 = fuzzy_tag if (not tier1_products and fuzzy_tag and fuzzy_tag != normalized) else normalized

    remaining_qs = base_qs.exclude(id__in=tier1_ids)

    tier2_products = []
    tier3_candidates = []

    for product in remaining_qs.iterator():

        tag_quality = _tag_match_quality(product.tags, search_term_t2)
        if tag_quality > 0:
            tier2_products.append((product, tag_quality))
        else:
            tier3_candidates.append(product)

    tier2_ids = {p.id for p, _ in tier2_products}

    tier2_results = []
    for product, tag_quality in tier2_products:

        score = round(0.50 + tag_quality, 4)
        match_type = "exact" if tag_quality >= 0.20 else "partial"
        tier2_results.append({
            'product': product,
            'relevance_score': score,
            'rank_reason': f"Tag match ({match_type})",
        })

    tier2_results.sort(key=lambda x: x['relevance_score'], reverse=True)

    tier3_results = []

    for product in tier3_candidates:
        name_lower = product.product_name.lower()
        desc_lower = product.product_description.lower()

        name_match = normalized in name_lower
        desc_match = normalized in desc_lower

        if name_match or desc_match:
            if name_match and desc_match:
                score = 0.40
                reason = "Name and description match"
            elif name_match:
                score = 0.35
                reason = "Name match"
            else:
                score = 0.20
                reason = "Description match"

            tier3_results.append({
                'product': product,
                'relevance_score': round(score, 4),
                'rank_reason': reason,
            })

    tier3_results.sort(key=lambda x: x['relevance_score'], reverse=True)

    all_results = tier1_results + tier2_results + tier3_results

    limited_results = all_results[:limit]

    output = []
    for item in limited_results:
        product = item['product']
        output.append({
            'id': product.id,
            'product_name': product.product_name,
            'product_description': product.product_description,
            'category': product.category,
            'tags': product.tags,
            'relevance_score': item['relevance_score'],
            'rank_reason': item['rank_reason'],
        })

    return output, len(all_results)
