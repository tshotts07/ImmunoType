"""Download the Hao 2021 PBMC 3' data (GSE164378) and the gene references.

Files go to data/raw/hao2021/ (not tracked by git), or to HAO_DATA_DIR if set.
Every file is checked against the SHA-256 used for the logged results. Files
that are already there and correct are not downloaded again.
"""

import urllib.request

from hao_common import DOWNLOADS, HAO_DIR, OPTIONAL_DOWNLOADS, check, display_path, sha256


def download(url, path):
    """Download to a temporary name first, so a broken download is never kept."""
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(path.name + ".part")
    with urllib.request.urlopen(url, timeout=120) as response, open(partial, "wb") as handle:
        while block := response.read(1 << 20):
            handle.write(block)
    return partial


def main():
    for name, (url, expected) in DOWNLOADS.items():
        path = HAO_DIR / name
        if path.exists():
            check(sha256(path) == expected, f"{display_path(path)} exists but its checksum is wrong; move it away and retry")
            print(f"OK (already there): {name}")
            continue
        print(f"Downloading {name}")
        partial = download(url, path)
        if sha256(partial) == expected:
            partial.rename(path)
            print(f"OK: {name} ({path.stat().st_size:,} bytes, sha256 verified)")
        else:
            partial.unlink()
            check(name in OPTIONAL_DOWNLOADS, f"checksum mismatch for {name}")
            print(f"SKIPPED: {name} has changed since the logged run. It is optional: "
                  "the tracked alias table is used instead.")


if __name__ == "__main__":
    main()
