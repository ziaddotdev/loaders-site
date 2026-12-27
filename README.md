# loaders-site
Public site for LOADERS (loaders.ziad.devs.li)

## Android release numbers

`index.html` is hand-written, but the Android release block (version, date, size, SHA-256,
VirusTotal link, download links, history entry, footer) is kept in step with the latest release by
`scripts/sync_android_release.py`. It reads the latest release of `ziaddotdev/loaders-media-collector`,
and when the page shows an older version it rewrites those fields, adding a history entry, and commits.

`.github/workflows/sync-android.yml` runs it hourly and on demand, so a new release reaches the page
without anyone editing HTML. To update immediately after publishing a release:

    gh workflow run sync-android.yml --repo ziaddotdev/loaders-site

To run it locally: `python3 scripts/sync_android_release.py` (`--check` reports without writing).

The Windows, Linux and CLI blocks are hand-maintained, because those builds are published in
`ziaddotdev/loaders-desktop-releases` and their SHA-256s come from the release assets.

## Screenshots

The walkthrough section is empty on purpose and hidden. See `SHOTS.md` for how an
image gets in.
