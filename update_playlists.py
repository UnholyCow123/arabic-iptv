import json, re, urllib.request
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent
SOURCES = {
    'Arabic': 'https://iptv-org.github.io/iptv/languages/ara.m3u',
    'Jordan': 'https://iptv-org.github.io/iptv/countries/jo.m3u',
    'Arab region': 'https://iptv-org.github.io/iptv/regions/arab.m3u',
    'Iraq': 'https://iptv-org.github.io/iptv/countries/iq.m3u',
    'Free-TV Iraqi entries': 'https://raw.githubusercontent.com/Free-TV/IPTV/master/playlist.m3u8',
}

def parse(text):
    block = []
    for line in text.splitlines():
        line = line.strip()
        if line.startswith('#EXTINF:'):
            block = [line]
        elif block and line.startswith('#'):
            block.append(line)
        elif block and line:
            if line.startswith(('http://', 'https://', 'rtmp://', 'rtsp://')):
                yield block + [line]
            block = []

def attr(line, name):
    m = re.search(r'\b' + name + r'="([^"]*)"', line)
    return m.group(1) if m else ''

def key(block):
    ident = attr(block[0], 'tvg-id').lower()
    if ident:
        return ident
    return block[-1]  # Similar names are not reliable duplicate evidence.

def quality(block):
    m = re.search(r'(\d{3,4})p', block[0])
    return (not bool(re.search(r'offline|not 24/7', block[0], re.I)), int(m.group(1)) if m else 0)

def write(name, entries):
    temp = ROOT / (name + '.tmp')
    temp.write_text('#EXTM3U\n' + '\n'.join('\n'.join(b) for b in entries) + '\n', encoding='utf-8')
    temp.replace(ROOT / name)

def main():
    def metadata(name):
        with urllib.request.urlopen('https://iptv-org.github.io/api/' + name + '.json', timeout=90) as response:
            return json.load(response)
    countries = {c['code']: c['name'] for c in metadata('countries')}
    channel_countries = {c['id'].lower(): c.get('country') for c in metadata('channels')}
    all_entries, iraq_entries, counts = [], [], {}
    for label, url in SOURCES.items():
        request = urllib.request.Request(url, headers={'User-Agent': 'Arabic-Iraq-playlist-updater/1.0'})
        with urllib.request.urlopen(request, timeout=90) as response:
            content = response.read().decode('utf-8-sig')
        if not content.lstrip().startswith('#EXTM3U'):
            raise RuntimeError('Invalid M3U source: ' + label)
        entries = list(parse(content))
        if label == 'Free-TV Iraqi entries':
            entries = [b for b in entries if re.search(r'\.iq(?:@|"|$)|group-title="[^"]*(?:Iraq|Kurdistan)', b[0], re.I)]
        if not entries and label != 'Free-TV Iraqi entries':
            raise RuntimeError('Empty source: ' + label)
        counts[label] = len(entries)
        all_entries.extend(entries)
        if label in ('Iraq', 'Free-TV Iraqi entries'):
            iraq_entries.extend(entries)
    reviewed = ROOT / 'reviewed.m3u'
    if reviewed.exists():
        entries = list(parse(reviewed.read_text(encoding='utf-8-sig')))
        counts['Reviewed broadcaster streams'] = len(entries)
        all_entries.extend(entries)
    # Official live page embeds this host; the direct path is documented at
    # github.com/ahmad-aabunaser/iptv/blob/main/arabic_channels.m3u.
    nahrain_url = 'https://stream.alnahrain.tv/AlnahrainTV/tracks-v1/index.fmp4.m3u8'
    try:
        with urllib.request.urlopen(nahrain_url, timeout=15) as response:
            if not response.read(4096).lstrip().startswith(b'#EXTM3U'):
                raise ValueError('Response is not an HLS manifest')
        nahrain_status = 'manifest reachable; playback not tested'
        nahrain_name = 'Al-Nahrain TV - النهرين'
    except Exception as error:
        nahrain_status = 'unavailable: ' + str(error)
        nahrain_name = 'Al-Nahrain TV - النهرين (currently unavailable)'
    all_entries.append([
        '#EXTINF:-1 tvg-id="AlNahrainTV.iq@SD" tvg-logo="https://www.alnahrain.com/templates/default/assets/images/black-logo.png" group-title="News",' + nahrain_name,
        nahrain_url,
    ])
    counts['Al-Nahrain manual addition'] = 1
    unique_urls = {}
    for b in all_entries:
        unique_urls.setdefault(b[-1], b)
    channels = {}
    for b in unique_urls.values():
        k = key(b)
        if k not in channels or quality(b) > quality(channels[k]):
            channels[k] = b
    iraq_keys = {key(b) for b in iraq_entries}
    def group(block):
        ident = attr(block[0], 'tvg-id').split('@')[0].lower()
        country = countries.get(channel_countries.get(ident), 'International / Unclassified')
        if key(block) in iraq_keys or ident.endswith('.iq'):
            country = 'Iraq'
        category = attr(block[0], 'group-title') or 'General'
        category = ' / '.join(sorted(set(category.split(';'))))
        label = country + ' | ' + category
        header = re.sub(r'\s+group-title="[^"]*"', '', block[0])
        split = re.search(r',(?=(?:[^"]*"[^"]*")*[^"]*$)', header)
        if split is None:
            raise ValueError('Missing channel name separator')
        pos = split.start()
        return [header[:pos] + ' group-title="' + label + '"' + header[pos:]] + block[1:]
    def order(block):
        label = attr(block[0], 'group-title')
        return (not label.startswith('Iraq | '), label.casefold(), key(block))
    ordered = sorted((group(b) for b in channels.values()), key=order)
    write('arabic-iraq.m3u', ordered)
    write('playlist.m3u', ordered)
    write('arabic-iraq-all-streams.m3u', sorted((group(b) for b in unique_urls.values()), key=order))
    write('iraq-only.m3u', [b for b in ordered if attr(b[0], 'group-title').startswith('Iraq | ')])
    report = dict(updated_utc=datetime.now(timezone.utc).isoformat(), sources=counts,
                  total_entries=len(all_entries), unique_streams=len(unique_urls),
                  unique_channels=len(channels), iraqi_channels=sum(attr(b[0], 'group-title').startswith('Iraq | ') for b in ordered),
                  groups=sorted({attr(b[0], 'group-title') for b in ordered}),
                  exact_url_duplicates_removed=len(all_entries)-len(unique_urls),
                  alternate_streams=len(unique_urls)-len(channels),
                  alnahrain_stream_status=nahrain_status,
                  duplicates_removed=len(all_entries)-len(channels),
                  playback_tested=False)
    (ROOT / 'playlist-report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2))

if __name__ == '__main__':
    main()
