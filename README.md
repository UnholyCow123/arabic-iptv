# Arabic and Iraqi broadcaster playlist

## Full community playlists

These additional playlists combine IPTV-org Arabic, Jordan, Arab-region and Iraq lists with Iraqi entries from Free-TV. They refresh in the same daily GitHub Actions job:

- [Arabic and Iraqi channels](https://raw.githubusercontent.com/UnholyCow123/arabic-iptv/main/arabic-iraq.m3u): one preferred stream per channel, with Iraqi channels first.
- [Iraq only](https://raw.githubusercontent.com/UnholyCow123/arabic-iptv/main/iraq-only.m3u): includes Kurdish and other Iraqi broadcasts.
- [All unique streams](https://raw.githubusercontent.com/UnholyCow123/arabic-iptv/main/arabic-iraq-all-streams.m3u): retains alternate URLs and variants.

These are community candidates, without the origin review applied to `playlist.m3u` below. Playback is not tested. `playlist-report.json` records source and output counts. Run `python update_playlists.py` to rebuild them; download failures leave existing playlists unchanged.

The channel list groups upstream IDs without their `@` variant suffix and chooses the highest advertised resolution, preferring entries not marked offline or intermittent. Entries without an ID use a normalized name, which can conflate similar names. The all-streams file removes only identical complete URLs and preserves alternatives. Neither selection method establishes stream availability.

## Reviewed playlist

Add this URL to Tiviate as an M3U playlist:

https://raw.githubusercontent.com/UnholyCow123/arabic-iptv/main/playlist.m3u

Enable daily playlist refresh. If desired, enable **Settings → Playback → Repeats as sources** and **Settings → Playlists → One number for repeats**. Those player features determine how alternate URLs are displayed; an M3U cannot itself guarantee automatic failover.

## Coverage and sources

This is a reviewed subset, **not all Arabic or Iraqi channels**. It combines candidates from IPTV-org's Arabic-language, Arab-world, Jordan and Iraq lists, the raw Iraq, France and UAE stream files, Free-TV, and official broadcaster pages. `sources.json` records sources and the explicit approval list. SaidChihabi/IPTV-Arabic-Channels is a guide pointing to the same Arabic list, not an additional playlist. Many other Iraq playlist directories and forks point to the same IPTV-org Iraq URL.

Iraqi coverage includes Arabic, Kurdish, Syriac, Turkmen and other distinct broadcasts where an official direct stream was verified. Altaghier is grouped under Iraq because it targets Iraqi viewers; its upstream ID remains `AltaghierTV.jo@SD`. `iraq-coverage.json` records a snapshot of the 140 Iraq-country entries in the IPTV-org channel database, including channels without a verified direct stream. That database is not a complete registry of every Iraqi broadcaster. `iraq-source-audit.json` records the initial source review; these two files are initial review snapshots, not daily audits.

Official player pages were checked for Altaghier, Al Jazeera, IMN and Al Rasheed. Other accepted URLs are either observed on the recorded official website or hosted on the broadcaster's own domain. This establishes broadcaster origin, not a blanket legal permission to reuse broadcasts. Third-party restreams without verified origin, credential-bearing URLs, signed/session URLs and paid services are excluded. Alsumaria's official player uses short-lived signed URLs; Kurdistan24's current official page embeds YouTube. Those are unsuitable for a permanent direct M3U link and are excluded unless a reviewed stable endpoint is added.

## Deduplication

Only identical complete stream URLs are removed. Different URLs remain as separate entries with the same full `tvg-id`, name and channel number when they represent the same channel/variant. Full IDs, including suffixes such as `@Arabic`, `@HD` or `@SD`, are retained. Similar names are never used to merge channels. Distinct regional and language IDs stay separate. Different URLs can still serve the same feed; these deliberately remain as backups. A URL assigned conflicting IDs is kept once and the conflict is recorded in `status.json`.

## Daily updates

GitHub Actions runs daily at **04:23 UTC**, and can be run manually from Actions → Update playlist. It refreshes upstream candidates, discovers current Al Jazeera endpoints from its official player, rebuilds approved entries, and records manifest checks in `status.json`. New unreviewed channels do not become trusted automatically. Approved seed endpoints remain in the playlist if temporarily unavailable; health failures are recorded rather than silently deleting backups.

If a required source is unavailable or malformed, the job fails and leaves the published playlist unchanged. Optional-source failures appear in `status.json`. No personal tokens or secrets are required; the workflow uses GitHub's temporary repository token to commit only playlist and status updates. Only playlist links are hosted here; video stays on broadcaster servers.

Scheduled jobs may be delayed or disabled by GitHub, including after repository inactivity. See [GitHub schedule documentation](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule). Check Actions and the timestamp in `status.json` if updates stop.

## Playback and rights limitations

Manifest checks establish that an HLS playlist and, where applicable, one child playlist respond. They do not prove video decoding, audio, geographic availability, segment access, or playback on a particular TV. Broadcasters can change URLs, require their official app, restrict territories, or remove content. GitHub raw responses can be cached. Tiviate and the user's TV have not been remotely tested. No EPG feed is included; IDs and available logos are retained to support a separately authorized guide.

Public accessibility and a community repository license do not grant rights to the underlying programmes, public screening or redistribution. Use only where broadcaster terms and local rights permit; use the official player where direct-player access is restricted. No DRM, geo restriction, login or access control is bypassed.

## Local rebuild

Run `python merge.py` with Python 3.12 or newer. No packages are needed.

Source metadata acknowledgments: [IPTV-org](https://github.com/iptv-org/iptv), [IPTV-org database](https://github.com/iptv-org/database), and [Free-TV](https://github.com/Free-TV/IPTV). Their repository licenses apply to their own materials, not to the broadcasts.
