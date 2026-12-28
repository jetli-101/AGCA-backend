import logging
import httpx
from bs4 import BeautifulSoup
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


def analyse_website(url: str) -> dict:
    result = {
        'url': url,
        'is_responsive': False,
        'has_ssl': url.startswith('https'),
        'has_broken_links': False,
        'performance_score': 0,
        'design_quality': 'poor',
        'missing_features': [],
        'findings': '',
        'title': '',
        'description': '',
    }

    try:
        r = httpx.get(url, timeout=15.0, follow_redirects=True, headers={
            'User-Agent': 'Mozilla/5.0 (compatible; SmoothSurfBot/1.0)'
        })
        r.raise_for_status()
        html = r.text
        soup = BeautifulSoup(html, 'html.parser')

        result['title'] = (soup.title.string or '').strip() if soup.title else ''
        meta_desc = soup.find('meta', attrs={'name': 'description'})
        result['description'] = meta_desc['content'].strip() if meta_desc and meta_desc.get('content') else ''

        viewport = soup.find('meta', attrs={'name': 'viewport'})
        result['is_responsive'] = viewport is not None

        score = 30
        if result['has_ssl']:
            score += 15
        if result['is_responsive']:
            score += 20

        missing = []
        text = html.lower()

        if 'booking' not in text and 'reserve' not in text and 'appointment' not in text:
            missing.append('Online booking system')
        if 'chat' not in text and 'whatsapp' not in text and 'messenger' not in text:
            missing.append('Live chat / messaging')
        if 'cart' not in text and 'shop' not in text and 'store' not in text:
            missing.append('E-commerce / online store')
        if not soup.find('form'):
            missing.append('Contact form')
            score -= 5
        else:
            score += 10

