#!/usr/bin/env python3
"""Verify that Wikipedia URLs in an i18n mapping CSV resolve to existing pages."""

import argparse
import concurrent.futures
import csv
import json
from pathlib import Path
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

DEFAULT_CSV = (
    Path(__file__).resolve().parents[1]
    / 'tridentine_calendar'
    / 'i18n'
    / 'fr'
    / 'wikipedia_urls.csv'
)
USER_AGENT = 'tridentine_calendar_link_checker/1.0'


def _extract_wiki_info(url: str) -> tuple[str, str]:
    parsed = urllib.parse.urlparse(url)
    path = parsed.path
    if path.startswith('/wiki/'):
        path = path[len('/wiki/'):]
    elif path.startswith('/'):
        path = path[1:]
    title = urllib.parse.unquote(path).replace('_', ' ')
    return parsed.netloc, title


def _check_wiki_api_batch(host: str, urls: list[str]) -> list[tuple[str, str]]:
    """Return list of (url, error_reason) for any URLs missing on `host`."""
    url_to_title = {u: _extract_wiki_info(u)[1] for u in urls}
    titles = list(dict.fromkeys(url_to_title.values()))
    params = urllib.parse.urlencode({
        'action': 'query',
        'titles': '|'.join(titles),
        'redirects': '1',
        'format': 'json',
    })
    api_url = f'https://{host}/w/api.php?{params}'
    req = urllib.request.Request(api_url, headers={'User-Agent': USER_AGENT})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = json.loads(resp.read().decode('utf-8'))
            break
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 3:
                wait = float(e.headers.get('Retry-After') or (2 ** attempt))
                time.sleep(wait)
                continue
            raise

    query = data.get('query', {})
    normalized = {
        item['from']: item['to'] for item in query.get('normalized', [])
    }
    redirects = {
        item['from']: item['to'] for item in query.get('redirects', [])
    }
    pages = query.get('pages', {})
    missing_titles = {
        page.get('title')
        for page in pages.values()
        if 'missing' in page or 'invalid' in page
    }

    errors: list[tuple[str, str]] = []
    for url, orig_title in url_to_title.items():
        cur = normalized.get(orig_title, orig_title)
        seen = set()
        while cur in redirects and cur not in seen:
            seen.add(cur)
            cur = redirects[cur]
        if cur in missing_titles:
            errors.append((url, 'page not found'))
    return errors


def _check_http(url: str) -> tuple[str, str] | None:
    req = urllib.request.Request(
        url, method='HEAD', headers={'User-Agent': USER_AGENT}
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            if resp.status >= 400:
                return (url, f'HTTP {resp.status}')
    except urllib.error.HTTPError as e:
        return (url, f'HTTP {e.code}')
    except Exception as e:
        return (url, str(e))
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        'csv_path',
        nargs='?',
        type=Path,
        default=DEFAULT_CSV,
        help='Path to the wikipedia_urls.csv file.',
    )
    parser.add_argument(
        '--columns',
        nargs='+',
        default=['fr'],
        help='CSV columns to check (default: fr; e.g. --columns en fr).',
    )
    parser.add_argument(
        '--http',
        action='store_true',
        help='Use direct HTTP HEAD requests instead of the Wikipedia API.',
    )
    args = parser.parse_args()

    urls: list[str] = []
    with args.csv_path.open('r', encoding='utf-8', newline='') as f:
        reader = csv.DictReader(f)
        for row in reader:
            for col in args.columns:
                val = (row.get(col) or '').strip()
                if val:
                    urls.append(val)

    urls = list(dict.fromkeys(urls))
    print(f'Checking {len(urls)} unique URLs from {args.csv_path}...')

    failures: list[tuple[str, str]] = []
    if args.http:
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            for result in pool.map(_check_http, urls):
                if result is not None:
                    failures.append(result)
    else:
        by_host: dict[str, list[str]] = {}
        for url in urls:
            host, _ = _extract_wiki_info(url)
            by_host.setdefault(host, []).append(url)
        for host, host_urls in by_host.items():
            for i in range(0, len(host_urls), 50):
                if i > 0:
                    time.sleep(0.5)
                batch = host_urls[i:i + 50]
                failures.extend(_check_wiki_api_batch(host, batch))

    if failures:
        print(f'\nFound {len(failures)} invalid URL(s):')
        for url, reason in failures:
            print(f'  - {url} ({reason})')
        return 1

    print('All URLs are valid.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
