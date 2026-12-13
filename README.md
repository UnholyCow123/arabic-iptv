# Arabic and Iraqi IPTV

Use this full grouped playlist on your TV:

https://raw.githubusercontent.com/UnholyCow123/arabic-iptv/main/playlist.m3u

`arabic-iraq.m3u` is an identical full-playlist alias. All Iraqi and non-Iraqi entries are retained. Groups are broad categories: News, Global, Sports, Entertainment, Movies, Series, Kids, Music, Religious, Documentary, Lifestyle and Education. General or unclassified channels appear under Global. Favorite channels use numbers 1–13 and 15–22 as specified in the user's TV photos; 14 and 23–100 stay unused. All other existing channels were shifted up by exactly 100 once. `favorite-numbers.json` records the pinned favorites, with Sharqiya News at 5; its extra stream remains above 100. `channel-numbers.json` permanently records assignments for each playlist; new channels receive the next unused number above 100. Daily refreshes preserve existing assignments, including when groups or stream URLs change. Removed channels retain their reserved number in the registry.

## Playlists

- `playlist.m3u` and `arabic-iraq.m3u`: full category grouped collection.
- `arabic-iraq-all-streams.m3u`: every unique stream URL, including alternatives.
- `iraq-only.m3u`: optional Iraqi subset; it does not replace the full list.
- `reviewed.m3u`: the previous broadcaster-reviewed subset. Its manifest checks are recorded in `status.json`.

## Sources and duplicates

The full collection combines IPTV-org Arabic-language, Arab-region, Jordan and Iraq lists, Iraqi Free-TV entries, and the reviewed broadcaster streams. SaidChihabi/IPTV-Arabic-Channels points to the same Arabic source.

Only identical complete URLs are removed from the all-streams playlist. For the main list, matching full upstream channel IDs identify alternate streams; different variant suffixes are preserved. Missing IDs are kept by URL rather than merged by similar names. Higher advertised resolution is preferred among alternatives with the same full ID, after preferring entries not marked offline or intermittent. Alternatives remain available in the all-streams file. These rules do not establish playback availability.

`playlist-report.json` records refreshed source counts, duplicate counts and groups. No non-Iraqi country is filtered out of the combined source collection. The optional Iraq-only file is the only country-filtered output.

## Daily refresh

Al-Nahrain TV (النهرين) is manually retained in `News`. Its official live page is https://www.alnahrain.com/pages/live and embeds `stream.alnahrain.tv`. The documented direct endpoint is checked daily; if unreachable, the entry is marked currently unavailable and the reason is recorded in `playlist-report.json`. Keeping this entry does not imply the stream currently works.

GitHub Actions runs daily at 04:23 UTC and supports manual runs. It first rebuilds and checks the reviewed subset using `merge.py`, saves it as `reviewed.m3u`, then runs `update_playlists.py` to publish the full collection. Required source failures stop publication. Enable playlist refresh in your TV app too.

For a local rebuild, run `python merge.py`, copy `playlist.m3u` to `reviewed.m3u`, then run `python update_playlists.py`. Python 3.12 or newer; no extra packages.

The full community collection has not undergone the broadcaster-origin review of `reviewed.m3u`. Community streams are not playback-tested; the reviewed subset's manifest checks do not prove video decoding, geographic availability or TV compatibility. No EPG is included. Streams remain on upstream servers and their availability and terms can change.

Sources: [IPTV-org](https://github.com/iptv-org/iptv), [IPTV-org database](https://github.com/iptv-org/database), [Free-TV](https://github.com/Free-TV/IPTV). Existing review snapshots remain in `iraq-coverage.json` and `iraq-source-audit.json`.
