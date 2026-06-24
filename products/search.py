"""
Three-tier relevance ranking search engine for products.

Tier 1 (Highest): Category matches the query
    → Score: 0.90 – 1.00
    → Sub-sorted by number of matching tags (more tags = higher)

Tier 2 (Medium): Tags contain the query term, but category doesn't match
    → Score: 0.50 – 0.70
    → Exact tag match scores higher than partial match

Tier 3 (Lowest): Product name or description contains the query
    → Score: 0.10 – 0.40
    → Name match scores higher than description-only match

Supports:
    - Case-insensitive matching
    - Partial matching (e.g., "phone" matches "smartphone")
    - Fuzzy matching for typos (e.g., "smartphne" → "smartphone")
"""
import difflib
from django.db.models import Q
from .models import Product


# Known categories and common search terms for fuzzy matching
KNOWN_CATEGORIES = ['smartphones', 'chargers', 'back covers']
KNOWN_TAGS = [
    '5g', 'android', 'battery', 'camera', 'fast-charging', 'mobile',
    'performance', 'screen', 'compact', 'compatible', 'durable',
    'efficient', 'portable', 'safe', 'grip', 'lightweight',
    'protection', 'shock-resistant', 'slim', 'stylish',
]


def _fuzzy_match(query, candidates, cutoff=0.7):
    """
    Find the closest match for a query among candidates using
    sequence matching. Returns the best match or None.
    """
    matches = difflib.get_close_matches(query, candidates, n=1, cutoff=cutoff)
    return matches[0] if matches else None


def _normalize_query(query):
    """Normalize the search query: strip and lowercase."""
    return query.strip().lower()


def _category_matches(category, query):
    """Check if a category matches the query (case-insensitive, partial)."""
    return query in category.lower()


def _count_matching_tags(tags, query):
    """Count how many tags match the query (partial, case-insensitive)."""
    count = 0
    for tag in tags:
        if query in tag.lower():
            count += 1
    return count


def _tag_match_quality(tags, query):
    """
    Determine the quality of tag matching.
    Returns a score bonus:
        - Exact match: 0.20
        - Partial match: 0.10
        - No match: 0.0
    """
    best = 0.0
    for tag in tags:
        tag_lower = tag.lower()
        if tag_lower == query:
            best = max(best, 0.20)  # Exact match
        elif query in tag_lower:
            best = max(best, 0.10)  # Partial match
    return best


def search_products(query, limit=20, category_filter=None):
    """
    Perform a three-tier relevance-ranked search.

    Args:
        query: The search string (e.g., "smartphone", "pro", "charger")
        limit: Maximum number of results to return
        category_filter: Optional category filter (e.g., "Smartphones")

    Returns:
        List of dicts, each containing product fields + relevance_score + rank_reason.
    """
    if not query:
        return [], 0

    normalized = _normalize_query(query)

    # Try fuzzy matching if the query doesn't directly match known terms
    fuzzy_category = _fuzzy_match(normalized, KNOWN_CATEGORIES)
    fuzzy_tag = _fuzzy_match(normalized, KNOWN_TAGS)
    is_fuzzy = False

    # Build the base queryset — apply category_filter if provided
    base_qs = Product.objects.all()
    if category_filter:
        base_qs = base_qs.filter(category__iexact=category_filter)

    # ---- Tier 1: Category match ----
    tier1_products = list(base_qs.filter(category__icontains=normalized))

    # If no direct category match and we have a fuzzy match, try that
    if not tier1_products and fuzzy_category and fuzzy_category != normalized:
        tier1_products = list(base_qs.filter(category__icontains=fuzzy_category))
        is_fuzzy = True

    tier1_ids = {p.id for p in tier1_products}

    # Score Tier 1 products
    tier1_results = []
    for product in tier1_products:
        search_term = fuzzy_category if is_fuzzy else normalized
        matching_tags = _count_matching_tags(product.tags, search_term)
        # Base score 0.90, bonus up to 0.10 based on matching tags
        tag_bonus = min(matching_tags * 0.02, 0.10)
        score = round(0.90 + tag_bonus, 4)

        tier1_results.append({
            'product': product,
            'relevance_score': score,
            'rank_reason': f"Category match{' (fuzzy)' if is_fuzzy else ''}",
        })

    # Sort Tier 1 by score descending
    tier1_results.sort(key=lambda x: x['relevance_score'], reverse=True)

    # ---- Tier 2: Tag match (but not already in Tier 1) ----
    # We need to check tags — since tags are stored as JSONField (list),
    # we use a broad filter then refine in Python.
    search_term_t2 = fuzzy_tag if (not tier1_products and fuzzy_tag and fuzzy_tag != normalized) else normalized

    # Get all products not in tier 1
    remaining_qs = base_qs.exclude(id__in=tier1_ids)

    tier2_products = []
    tier3_candidates = []

    for product in remaining_qs.iterator():
        # Check tag match
        tag_quality = _tag_match_quality(product.tags, search_term_t2)
        if tag_quality > 0:
            tier2_products.append((product, tag_quality))
        else:
            tier3_candidates.append(product)

    tier2_ids = {p.id for p, _ in tier2_products}

    # Score Tier 2 products
    tier2_results = []
    for product, tag_quality in tier2_products:
        # Base score 0.50, bonus based on tag match quality
        score = round(0.50 + tag_quality, 4)
        match_type = "exact" if tag_quality >= 0.20 else "partial"
        tier2_results.append({
            'product': product,
            'relevance_score': score,
            'rank_reason': f"Tag match ({match_type})",
        })

    # Sort Tier 2 by score descending
    tier2_results.sort(key=lambda x: x['relevance_score'], reverse=True)

    # ---- Tier 3: Name or description match ----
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

    # Sort Tier 3 by score descending
    tier3_results.sort(key=lambda x: x['relevance_score'], reverse=True)

    # ---- Combine all tiers ----
    all_results = tier1_results + tier2_results + tier3_results

    # Apply limit
    limited_results = all_results[:limit]

    # Format output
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
