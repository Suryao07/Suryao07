"""Generate the profile's public TryHackMe card; no credentials or bypasses."""
import argparse
import datetime as dt
import json
import math
import time
from pathlib import Path
from html import escape
from email.utils import parsedate_to_datetime
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'profile' / 'tryhackme.svg'
USERNAME = 'suryao07'
URL = 'https://tryhackme.com/api/v2/public-profile?username=suryao07'
RETRY_ATTEMPTS = 3
MAX_RETRY_AFTER = 60


def number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if not math.isfinite(value) or value < 0:
        return None
    return value


def count(value):
    value = number(value)
    return value if value is not None and value == int(value) else None


def retry_delay(error, attempt):
    retry_after = error.headers.get('Retry-After') if error.headers else None
    if retry_after:
        try:
            delay = float(retry_after)
        except ValueError:
            try:
                retry_time = parsedate_to_datetime(retry_after)
                if retry_time.tzinfo is None:
                    retry_time = retry_time.replace(tzinfo=dt.timezone.utc)
                delay = (retry_time - dt.datetime.now(dt.timezone.utc)).total_seconds()
            except (TypeError, ValueError, OverflowError):
                delay = 2 ** attempt
        if delay > MAX_RETRY_AFTER:
            return None
        return max(0, delay)
    return 2 ** attempt


def fetch():
    # Bounded retries remain ordinary public requests, without authentication,
    # CAPTCHA handling, proxies, or browser impersonation.
    req = Request(URL, headers={'Accept': 'application/json', 'User-Agent': 'SuryaProfileStats/1.0'})
    for attempt in range(RETRY_ATTEMPTS):
        try:
            with urlopen(req, timeout=20) as res:
                if res.headers.get_content_type() != 'application/json':
                    raise ValueError('Public endpoint did not return JSON')
                payload = json.loads(res.read(1_000_001))
            break
        except HTTPError as error:
            if error.code != 429 or attempt == RETRY_ATTEMPTS - 1:
                raise
            delay = retry_delay(error, attempt)
            if delay is None:
                raise
            error.close()
            time.sleep(delay)
    if not isinstance(payload, dict) or payload.get('status') != 'success' or not isinstance(payload.get('data'), dict):
        raise ValueError('Unexpected public profile response')
    data = payload['data']
    if not isinstance(data.get('username'), str) or data['username'].casefold() != USERNAME.casefold():
        raise ValueError('Profile response does not match requested username')
    return data


def format_count(value):
    value = count(value)
    return '—' if value is None else f'{int(value):,}'


def percent(value):
    value = number(value)
    return '—' if value is None or value > 100 else f'Top {value:g}%'


def render(data, note):
    rank = format_count(data.get('rank'))
    rank = f'#{rank}' if rank != '—' else rank
    level = count(data.get('level'))
    level = f'0x{int(level):X}' if level is not None else '—'
    tiles = [
        ('GLOBAL PERCENTILE', percent(data.get('topPercentage'))),
        ('WORLD RANK', rank),
        ('POINTS', format_count(data.get('totalPoints'))),
        ('ROOMS COMPLETED', format_count(data.get('completedRoomsNumber'))),
        ('BADGES EARNED', format_count(data.get('badgesNumber'))),
        ('LEVEL', level),
    ]
    if not any(value != '—' for _, value in tiles):
        raise ValueError('No recognized public metrics in response')
    fragments = []
    for index, (label, value) in enumerate(tiles):
        x, y = 20 + (index % 3)*240, 100 + (index // 3)*88
        fragments.append(f'<g transform="translate({x} {y})"><rect width="230" height="78" rx="9" fill="#111b3b" stroke="#283d68"/><text x="14" y="22" fill="#a6b8d6" font-size="11" letter-spacing="0.7">{escape(label)}</text><text x="14" y="56" fill="#70a8ff" font-size="25" font-weight="bold">{escape(value)}</text></g>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="760" height="316" viewBox="0 0 760 316" role="img" aria-label="TryHackMe progress for {USERNAME}">
<title>TryHackMe progress — {USERNAME}</title>
<rect x="0.5" y="0.5" width="759" height="315" rx="14" fill="#0a0f2e" stroke="#4F8EF7"/>
<g font-family="monospace">
<circle cx="25" cy="25" r="4" fill="#4F8EF7"/><circle cx="39" cy="25" r="4" fill="#395b96"/><circle cx="53" cy="25" r="4" fill="#263a65"/>
<text x="70" y="30" fill="#9bb1d9" font-size="12">$ tryhackme --profile {USERNAME}</text>
<path d="M20 43H740" stroke="#283d68"/>
<text x="20" y="76" fill="#e5eeff" font-weight="bold" font-size="24">TRYHACKME / PROGRESS</text>
{''.join(fragments)}
<text x="20" y="297" fill="#a6b8d6" font-size="11">{escape(note)}</text>
</g></svg>\n'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manual-json', type=Path, help='Optional JSON of your own verified public numbers (see setup guide).')
    args = parser.parse_args()
    try:
        if args.manual_json:
            data = json.loads(args.manual_json.read_text(encoding='utf-8'))
            if not isinstance(data, dict):
                raise ValueError('Expected a JSON object')
            note = 'Manually supplied snapshot · '
        else:
            data = fetch()
            note = 'Public profile snapshot · '
        date = dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d UTC')
        svg = render(data, note + date + ' · — = unavailable')
    except (OSError, HTTPError, URLError, ValueError, TypeError, OverflowError) as err:
        print(f'Refresh failed: {err}. Existing card was not changed.')
        return 1
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    temp = OUTPUT.with_suffix('.tmp')
    temp.write_text(svg, encoding='utf-8')
    temp.replace(OUTPUT)
    print(f'Updated {OUTPUT.relative_to(ROOT)}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
