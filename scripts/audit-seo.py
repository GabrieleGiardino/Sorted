"""Audit static HTML, sitemap and (optionally) public HTTP responses. No dependencies."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from html.parser import HTMLParser
import json
from pathlib import Path
import subprocess
from urllib.parse import urljoin, urlsplit
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = 'https://sortedbros.com'


class Page(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.canonicals = []
        self.robots = []
        self.links = []
        self.alternates = {}
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'link' and attrs.get('rel') == 'canonical':
            self.canonicals.append(attrs.get('href'))
        if tag == 'link' and attrs.get('hreflang'):
            self.alternates[attrs['hreflang']] = attrs.get('href')
        if tag == 'meta' and attrs.get('name', '').lower() in ('robots', 'googlebot'):
            self.robots.append(attrs.get('content', '').lower())
        if tag == 'a' and attrs.get('href'):
            self.links.append(attrs['href'])

    @property
    def noindex(self):
        return any('noindex' in value or 'none' in value.split(',') for value in self.robots)


def page_url(path):
    relative = path.relative_to(ROOT).as_posix()
    return ORIGIN + '/' + (relative[:-10] if relative.endswith('index.html') else relative)


def local_audit():
    errors = []
    pages = {}
    for path in ROOT.rglob('*.html'):
        if any(part.startswith('.') or part == 'node_modules' for part in path.relative_to(ROOT).parts):
            continue
        pages[page_url(path)] = Page(path.read_text())
    indexable = {url for url, page in pages.items() if not page.noindex}
    tree = ET.parse(ROOT / 'sitemap.xml')
    entries = tree.findall('{*}url')
    urls = [entry.find('{*}loc').text for entry in entries]
    if len(set(urls)) != len(urls):
        errors.append('Duplicate sitemap URLs')
    if set(urls) != indexable:
        errors.append(f'Sitemap mismatch: missing={sorted(indexable - set(urls))}, extra={sorted(set(urls) - indexable)}')
    for url, page in pages.items():
        if not page.noindex and page.canonicals != [url]:
            errors.append(f'{url}: expected one self canonical, found {page.canonicals}')
        for language, alternate in page.alternates.items():
            target = pages.get(alternate)
            if alternate not in indexable or target.alternates != page.alternates:
                errors.append(f'{url}: nonreciprocal or nonindexable hreflang {language}={alternate}')
        for href in page.links:
            target = urlsplit(urljoin(url, href))
            if target.hostname not in ('sortedbros.com', 'www.sortedbros.com'):
                continue
            if target.scheme != 'https' or target.hostname != 'sortedbros.com':
                errors.append(f'{url}: noncanonical host/protocol in {href}')
            path = target.path
            disk = ROOT / path.lstrip('/')
            if disk.is_dir():
                if not path.endswith('/'):
                    errors.append(f'{url}: directory link redirects: {href}')
                disk = disk / 'index.html'
            if not disk.is_file():
                errors.append(f'{url}: missing internal target {href}')
            if path.endswith('/index.html'):
                errors.append(f'{url}: explicit index alias {href}')
    for entry in entries:
        url = entry.find('{*}loc').text
        alternates = {node.attrib['hreflang']: node.attrib['href'] for node in entry.findall('{http://www.w3.org/1999/xhtml}link')}
        if url in pages and alternates != pages[url].alternates:
            errors.append(f'{url}: sitemap and HTML hreflang differ')
    robots = (ROOT / 'robots.txt').read_text()
    if 'Sitemap: ' + ORIGIN + '/sitemap.xml' not in robots:
        errors.append('Missing canonical sitemap declaration in robots.txt')
    if any(line.strip().lower() in ('disallow: /', 'disallow: /shop/') for line in robots.splitlines()):
        errors.append('robots.txt blocks public pages')
    return {'pages': len(pages), 'indexable': len(indexable), 'errors': errors}, pages


def fetch(url):
    # Keep every HTTP response, including the initial status and Location.
    result = subprocess.run(['curl', '-sS', '-L', '--max-redirs', '8', '--max-time', '30',
                             '-D', '-', '-w', '\nSEO_FINAL_URL:%{url_effective}', url],
                            text=True, capture_output=True)
    content = result.stdout
    chain = []
    while content.startswith('HTTP/'):
        headers, separator, content = content.partition('\n\n')
        if not separator:
            break
        lines = headers.splitlines()
        fields = dict(line.split(':', 1) for line in lines[1:] if ':' in line)
        fields = {key.lower(): value.strip() for key, value in fields.items()}
        chain.append({'status': int(lines[0].split()[1]),
                      'location': fields.get('location'), 'x_robots_tag': fields.get('x-robots-tag')})
    body, _, final = content.rpartition('\nSEO_FINAL_URL:')
    page = Page(body)
    extra = {}
    if url.endswith('/sitemap.xml'):
        try:
            extra['sitemap_urls'] = [node.text for node in ET.fromstring(body).findall('{*}url/{*}loc')]
        except ET.ParseError:
            extra['sitemap_urls'] = []
    if url.endswith('/robots.txt'):
        extra['robots_txt'] = body
    return {'url': url, 'chain': chain, 'final_url': final, **extra,
            'canonical': page.canonicals, 'meta_robots': page.robots,
            'error': result.stderr if result.returncode else None}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--live', action='store_true')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    local, pages = local_audit()
    report = {'checked_at': datetime.now(timezone.utc).isoformat(), 'local': local}
    if args.live:
        aliases = [ORIGIN + path for path in ['/en', '/en/landing', '/en/landing/', '/landing',
                  '/index.html', '/shop/index.html', '/blog/index.html', '/privacy', '/thanks.html',
                  '/checkout-success.html', '/not-a-page-seo-audit', '/robots.txt', '/sitemap.xml']]
        aliases += ['http://sortedbros.com/', 'http://www.sortedbros.com/',
                    'https://www.sortedbros.com/', 'https://sortedbros.netlify.app/shop/']
        urls = sorted(set(pages) | set(aliases))
        with ThreadPoolExecutor(max_workers=6) as pool:
            report['http'] = list(pool.map(fetch, urls))
        issues = []
        sitemap = next(result for result in report['http'] if result['url'] == ORIGIN + '/sitemap.xml')
        expected = {url for url, page in pages.items() if not page.noindex}
        actual = set(sitemap['sitemap_urls'])
        if actual != expected:
            issues.append(f'Live sitemap differs: missing={sorted(expected - actual)}, extra={sorted(actual - expected)}')
        for result in report['http']:
            url = result['url']
            if url not in pages:
                continue
            if result['error'] or not result['chain']:
                issues.append(f'{url}: request failed')
            elif not pages[url].noindex:
                if len(result['chain']) != 1 or result['chain'][0]['status'] != 200:
                    issues.append(f'{url}: canonical URL does not return a direct 200')
                if result['canonical'] != [url]:
                    issues.append(f'{url}: live canonical mismatch {result["canonical"]}')
                directives = ' '.join(result['meta_robots']) + ' ' + str(result['chain'][-1]['x_robots_tag'])
                if 'noindex' in directives.lower():
                    issues.append(f'{url}: live page is noindex')
            elif not any('noindex' in value for value in result['meta_robots']) and not any('noindex' in str(hop['x_robots_tag']) for hop in result['chain']):
                issues.append(f'{url}: confirmation page is indexable on live')
        report['live_issues'] = issues
    if args.output:
        args.output.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report if not args.output else {'local': local, 'live_issues': report.get('live_issues'), 'report': str(args.output)}, indent=2))
    return 1 if local['errors'] or report.get('live_issues') else 0


if __name__ == '__main__':
    raise SystemExit(main())
