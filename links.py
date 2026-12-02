import re
from urllib.parse import urlparse
from urllib.request import Request, urlopen

SHORTENERS = ["bit.ly", "tinyurl.com", "cutt.ly", "t.ly", "rb.gy", "is.gd"]
BAD_ENDINGS = [".xyz", ".top", ".click", ".online", ".site", ".info", ".shop"]
OFFICIAL = {
    "absher": "absher.sa",
    "rajhi": "alrajhibank.com.sa",
    "alahli": "alahli.com",
    "spl": "spl.com.sa",
    "aramex": "aramex.com",
}


def find_urls(text):
    return re.findall(r"https?://\S+|www\.\S+|[a-zA-Z0-9-]+\.[a-zA-Z.]{2,}\S*", text)


def expand_url(url):
    try:
        request = Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urlopen(request, timeout=5) as response:
            return response.geturl()
    except Exception:
        return None


def check_url(url, follow=True):
    warnings = []
    score = 0

    if url.startswith("http://"):
        warnings.append("الرابط بدون HTTPS، يعني الاتصال غير مشفر")
        score += 15

    if not url.startswith("http"):
        url = "https://" + url

    host = urlparse(url).netloc.lower()

    if host in SHORTENERS:
        warnings.append("رابط مختصر يخفي الموقع الحقيقي")
        score += 25
        if follow:
            final_url = expand_url(url)
            if final_url and urlparse(final_url).netloc.lower() != host:
                inner = check_url(final_url, follow=False)
                warnings.append(f"يوديك فعليًا إلى: {inner['host']}")
                warnings.extend(inner["warnings"])
                score += inner["score"]

    for ending in BAD_ENDINGS:
        if host.endswith(ending):
            warnings.append(f"الامتداد {ending} يكثر استخدامه في الاحتيال")
            score += 20

    for name, official in OFFICIAL.items():
        if name in host and not host.endswith(official):
            warnings.append(f"يستخدم اسم {name} لكنه مو الموقع الرسمي ({official})")
            score += 40

    return {"host": host, "score": min(score, 100), "warnings": warnings}