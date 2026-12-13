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
    ident = attr(block[0], 'tvg-id').split('@')[0].lower()
    if ident:
        return ident
    name = block[0].split(',', 1)[-1].lower()
    name = re.sub(r'\([^)]*\)|\[[^]]*\]|\b(?:uhd|fhd|hd|sd|4k)\b', '', name)
    return re.sub(r'[^\w]', '', name)

def quality(block):
    m = re.search(r'(\d{3,4})p', block[0])
    return (not bool(re.search(r'offline|not 24/7', block[0], re.I)), int(m.group(1)) if m else 0)

def write(name, entries):
    temp = ROOT / (name + '.tmp')
    temp.write_text('#EXTM3U\n' + '\n'.join('\n'.join(b) for b in entries) + '\n', encoding='utf-8')
    temp.replace(ROOT / name)

def main():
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
    unique_urls = {}
    for b in all_entries:
        unique_urls.setdefault(b[-1], b)
    channels = {}
    for b in unique_urls.values():
        k = key(b)
        if k not in channels or quality(b) > quality(channels[k]):
            channels[k] = b
    iraq_keys = {key(b) for b in iraq_entries}
    ordered = sorted(channels.values(), key=lambda b: (key(b) not in iraq_keys, key(b)))
    write('arabic-iraq.m3u', ordered)
    write('arabic-iraq-all-streams.m3u', sorted(unique_urls.values(), key=key))
    write('iraq-only.m3u', [b for b in ordered if key(b) in iraq_keys])
    report = dict(updated_utc=datetime.now(timezone.utc).isoformat(), sources=counts,
                  total_entries=len(all_entries), unique_streams=len(unique_urls),
                  unique_channels=len(channels), iraqi_channels=sum(key(b) in iraq_keys for b in ordered),
                  duplicates_removed=len(all_entries)-len(channels),
                  playback_tested=False)
    (ROOT / 'playlist-report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2))

if __name__ == '__main__':
    main()
