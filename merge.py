"""Build a reviewed broadcaster-link playlist; standard library only."""
import concurrent.futures
import datetime
import html
import json
from pathlib import Path
import re
import urllib.error
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parent
HEADERS = {'User-Agent': 'Mozilla/5.0 (Arabic broadcaster playlist)'}


def fetch(url):
    req = urllib.request.Request(urllib.parse.quote(url, safe=':/?=&%#'), headers=HEADERS)
    with urllib.request.urlopen(req, timeout=25) as response:
        return response.read(8_000_000).decode('utf-8-sig', 'replace')


def safe_url(url):
    p = urllib.parse.urlsplit(url)
    # Never publish credentials, session tokens or expiring signed links.
    return (p.scheme in ('http', 'https') and bool(p.hostname) and
            not p.username and not p.password and not p.query and not p.fragment)


def parse(text):
    if not text.lstrip().startswith('#EXTM3U'):
        raise ValueError('Not an M3U playlist')
    info = None
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith('#EXTINF:'):
            attrs = dict(re.findall(r'([\w-]+)="([^"]*)"', line))
            info = {'id': attrs.get('tvg-id', ''), 'logo': attrs.get('tvg-logo', ''),
                    'name': line.split(',', 1)[-1], 'options': []}
        elif info and line.startswith(('#EXTVLCOPT:', '#KODIPROP:')):
            # Preserve supported HTTP playback options, never execute anything.
            if line.startswith(('#EXTVLCOPT:http-referrer=', '#EXTVLCOPT:http-user-agent=')):
                info['options'].append(line)
        elif info and line and not line.startswith('#'):
            yield dict(info, url=line)
            info = None


def check(url):
    try:
        text = fetch(url)
        if not text.lstrip().startswith('#EXTM3U'):
            return 'not_hls'
        # Check one variant playlist too. This is not a TV playback test.
        if '#EXT-X-STREAM-INF' in text:
            variant = next(x.strip() for x in text.splitlines() if x.strip() and not x.startswith('#'))
            child = fetch(urllib.parse.urljoin(url, variant))
            if not child.lstrip().startswith('#EXTM3U'):
                return 'invalid_variant'
        return 'manifest_ok'
    except urllib.error.HTTPError as error:
        return 'http_' + str(error.code)
    except Exception as error:
        return type(error).__name__


def clean(value):
    return re.sub(r'[\r\n"]', '', value)


def main():
    config = json.loads((ROOT / 'sources.json').read_text(encoding='utf-8'))
    approved = {c['id']: c for c in config['channels']}
    source_urls = list(dict.fromkeys(config['sources']))
    source_status = {}
    entries = []
    def load(url):
        try:
            return url, list(parse(fetch(url))), 'ok'
        except Exception as error:
            return url, [], type(error).__name__
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        for url, items, status in pool.map(load, source_urls):
            source_status[url] = status
            entries.extend(dict(e, source=url) for e in items)
    # Critical original lists must all load: preserve the previous published playlist on failure.
    for url in config['required_sources']:
        if source_status.get(url) != 'ok':
            raise RuntimeError('Required public source unavailable; existing playlist left untouched')
    for c in config['channels']:
        for url in c.get('approved_urls', []):
            entries.append(dict(id=c['id'], name=c['name'], logo='', options=[], url=url,
                                source=c['official_page']))
    # Discover current AJ endpoints only from its official player and approved CDN paths.
    aj_page = 'https://www.aljazeera.net/video/live'
    try:
        text = html.unescape(fetch(aj_page)).replace('\\/', '/')
        for cid, code in [('AlJazeera.qa@Arabic','AJA'), ('AlJazeera2.qa@HD','AJA2'),
                          ('AlJazeeraMubasher.qa@SD','AJM'), ('AlJazeeraDocumentary.qa@SD','AJD')]:
            pattern = r'https://live-hls-web-[A-Za-z0-9-]+\.thehlive\.com/' + code + r'/index\.m3u8'
            for url in sorted(set(re.findall(pattern, text))):
                entries.append(dict(id=cid, name=approved[cid]['name'], logo='', options=[],
                                    url=url, source=aj_page))
    except Exception:
        pass  # Reviewed seed URLs remain available if the official page is temporarily inaccessible.
    selected = {}
    skipped = set()
    duplicates = 0
    conflicts = []
    for e in entries:
        cid, url = e['id'], e['url']
        c = approved.get(cid)
        if not c or not safe_url(url):
            if '.iq@' in cid:
                skipped.add(cid)
            continue
        permitted = url in c.get('approved_urls', []) or any(url.startswith(p) for p in c.get('approved_prefixes', []))
        # Dynamically observed AJ endpoints are constrained by official page and exact channel path.
        permitted |= e['source'] == aj_page and url.endswith('/index.m3u8') and '.thehlive.com/' in url
        if not permitted:
            if '.iq@' in cid:
                skipped.add(cid)
            continue
        if url in selected:
            duplicates += 1
            if selected[url]['id'] != cid:
                conflicts.append({'url': url, 'kept_id': selected[url]['id'], 'other_id': cid})
            if not selected[url]['logo'] and e['logo']:
                selected[url]['logo'] = e['logo']
        else:
            selected[url] = e
    if not selected:
        raise RuntimeError('Refusing to publish an empty playlist')
    items = sorted(selected.values(), key=lambda e: (approved[e['id']]['country'] != 'Iraq',
                   approved[e['id']]['country'], e['id'], e['url']))
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        health = dict(zip([e['url'] for e in items], pool.map(check, [e['url'] for e in items])))
    # Stable identity includes the entire upstream ID, including any variant suffix.
    numbers = {cid: i + 1 for i, cid in enumerate(dict.fromkeys(e['id'] for e in items))}
    output = ['#EXTM3U', '#PLAYLIST:Arabic and Iraqi broadcaster streams']
    index = []
    for e in items:
        c = approved[e['id']]
        attrs = {'tvg-id': e['id'], 'tvg-name': c['name'], 'tvg-chno': str(numbers[e['id']]),
                 'group-title': c['country']}
        if e['logo'] and safe_url(e['logo']):
            attrs['tvg-logo'] = e['logo']
        output.append('#EXTINF:-1 ' + ' '.join(f'{k}="{clean(v)}"' for k,v in attrs.items()) + ',' + clean(c['name']))
        output.extend(e['options'])
        output.append(e['url'])
        index.append({'id': e['id'], 'name': c['name'], 'country': c['country'], 'url': e['url'],
                      'health': health[e['url']], 'official_page': c['official_page']})
    report = {'updated_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
              'channels_and_variants': len(numbers), 'streams': len(items),
              'iraqi_channels_and_variants': len({e['id'] for e in index if e['country']=='Iraq'}),
              'duplicate_urls_removed': duplicates, 'sources': source_status, 'id_conflicts': conflicts,
              'unapproved_iraqi_candidate_ids': sorted(skipped - numbers.keys()), 'streams_detail': index,
              'limitations': ['Manifest checks do not prove video decoding or playback in Tiviate.',
                 'Failed streams are retained as backups; geo-blocks and temporary outages vary by location.',
                 'Reviewed public broadcaster links only; not every Arabic or Iraqi channel is included.',
                 'No EPG feed is supplied. IDs are preserved for users to map an independently licensed guide.',
                 'A playlist or repository license does not license the underlying broadcasts.']}
    (ROOT / 'playlist.m3u').write_text('\n'.join(output)+'\n', encoding='utf-8')
    (ROOT / 'status.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:report[k] for k in ['channels_and_variants','iraqi_channels_and_variants','streams','duplicate_urls_removed']}))


if __name__ == '__main__':
    main()
