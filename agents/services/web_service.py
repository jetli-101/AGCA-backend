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

        links = soup.find_all('link', rel='stylesheet')
        scripts = soup.find_all('script')
        if len(links) > 0 and len(scripts) > 0:
            score += 10

        images = soup.find_all('img')
        images_with_alt = [i for i in images if i.get('alt')]
        if images and len(images_with_alt) < len(images) / 2:
            missing.append('Image alt text / accessibility')

        if not soup.find('meta', attrs={'property': 'og:title'}):
            missing.append('Social media meta tags')

        analytics_found = any(s for s in scripts if s.get('src') and ('analytics' in s['src'] or 'gtag' in s['src'] or 'gtm' in s['src']))
        if not analytics_found:
            missing.append('Web analytics')

        score = max(0, min(100, score))
        result['performance_score'] = score
        result['missing_features'] = missing

        if score >= 70:
            result['design_quality'] = 'good'
        elif score >= 40:
            result['design_quality'] = 'average'
        else:
            result['design_quality'] = 'poor'

        findings = []
        if not result['is_responsive']:
            findings.append('Not mobile-responsive')
        if not result['has_ssl']:
            findings.append('No SSL certificate')
        if missing:
            findings.append(f'Missing: {", ".join(missing[:3])}')
        result['findings'] = '. '.join(findings) if findings else 'Website meets basic standards.'

    except httpx.ConnectError:
        result['findings'] = 'Website unreachable — connection failed.'
    except httpx.HTTPStatusError as e:
        result['findings'] = f'Website returned error: {e.response.status_code}'
    except Exception as e:
        result['findings'] = f'Analysis failed: {str(e)[:100]}'
        logger.error(f'Website analysis error for {url}: {e}')

    return result


def search_businesses(query: str, country: str = '') -> list:
    """Search for businesses using web scraping. Returns basic info."""
    results = []
    search_query = f'{query} {country} businesses'.strip()

    try:
        r = httpx.get(
            'https://html.duckduckgo.com/html/',
            params={'q': search_query},
            timeout=15.0,
            headers={'User-Agent': 'Mozilla/5.0 (compatible; SmoothSurfBot/1.0)'},
        )
        soup = BeautifulSoup(r.text, 'html.parser')

        for item in soup.select('.result')[:10]:
            title_el = item.select_one('.result__title a')
            snippet_el = item.select_one('.result__snippet')
            if title_el:
                href = title_el.get('href', '')
                parsed = urlparse(href)
                results.append({
                    'name': title_el.get_text(strip=True),
                    'website': f'{parsed.scheme}://{parsed.netloc}' if parsed.netloc else href,
                    'description': snippet_el.get_text(strip=True) if snippet_el else '',
                })
    except Exception as e:
        logger.error(f'Search failed for "{search_query}": {e}')

    return results
