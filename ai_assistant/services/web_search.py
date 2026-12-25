import logging
from ddgs import DDGS

logger = logging.getLogger(__name__)

MAX_RESULTS = 5


def search_web(query):
    query = (query or "").strip()

    if not query:
        return []

    try:
        with DDGS() as ddgs:
            results = list(
                ddgs.text(
                    query,
                    max_results=MAX_RESULTS,
                    safesearch="moderate",
                )
            )

        cleaned_results = []

        for item in results:
            title = item.get("title", "")
            url = item.get("href", "")
            body = item.get("body", "")

            if not title or not url:
                continue

            cleaned_results.append({
                "title": title,
                "url": url,
                "snippet": body[:1200],
            })

        logger.info(
            "MOMKEN AI: Web search completed. Query=%s Results=%s",
            query[:150],
            len(cleaned_results),
        )

        return cleaned_results

    except Exception:
        logger.exception("MOMKEN AI: Web search failed.")
        return []
def should_search_web(query):
    query = (query or "").strip().lower()

    if not query:
        return False

    search_indicators = [
        "أحدث", "آخر", "حاليًا", "اليوم", "الآن",
        "سعر", "أسعار", "إحصائيات", "إحصائيات",
        "عدد المدارس", "عدد السكان",
        "ابحث", "ابحث عن", "مصادر", "مصدر",
        "رابط", "موقع", "أخبار", "تحديث",
        "2026", "2027",
        "latest", "current", "today", "now",
        "search", "look up", "news", "source",
        "sources", "price", "statistics",
    ]

    return any(
        indicator in query
        for indicator in search_indicators
    )