"""Release update checker for Mailu LD (tracks main_ld ld-release.json)."""

from datetime import datetime, timezone
import json
import re
import threading
import time
from urllib.error import URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen


DEFAULT_CHANNEL = 'main_ld'
DEFAULT_REPO_URL = 'https://github.com/LastDreamTeam/Mailu_LDVersion'
DEFAULT_MANIFEST_URL = (
    'https://raw.githubusercontent.com/LastDreamTeam/'
    'Mailu_LDVersion/main_ld/ld-release.json'
)
DEFAULT_INTERVAL_SECONDS = 86400
MAX_MANIFEST_BYTES = 65536
FETCH_TIMEOUT_SECONDS = 5

_LD_TAG_RE = re.compile(r'ld[-.](\d{4})\.(\d{2})\.(\d{2})\.(\d+)')
_LD_VER_RE = re.compile(r'\+ld\.(\d{4})(\d{2})(\d{2})\.(\d+)')

_cache_lock = threading.Lock()
_cache = {
    'url': None,
    'fetched_at': 0.0,
    'result': None,
}


def _is_enabled(value):
    if isinstance(value, bool):
        return value
    if value is None:
        return True
    return str(value).strip().lower() not in ('0', 'false', 'off', 'no', '')


def _parse_ld_tuple(version_text):
    text = (version_text or '').strip()
    if not text:
        return None
    if match := _LD_VER_RE.search(text):
        return tuple(int(part) for part in match.groups())
    if match := _LD_TAG_RE.search(text):
        return tuple(int(part) for part in match.groups())
    return None


def _is_update_available(current_version, latest_version, latest_tag):
    current = (current_version or '').strip()
    latest = (latest_version or '').strip()
    tag = (latest_tag or '').strip()
    if not latest and not tag:
        return False
    if current in (latest, tag):
        return False
    current_tuple = _parse_ld_tuple(current)
    latest_tuple = _parse_ld_tuple(latest) or _parse_ld_tuple(tag)
    if current_tuple and latest_tuple:
        return latest_tuple > current_tuple
    if latest_tuple and not current_tuple:
        return True
    return bool(latest and current and current != latest)


def _validate_manifest_url(url):
    parsed = urlparse((url or '').strip())
    if parsed.scheme != 'https' or not parsed.netloc:
        raise ValueError('Update manifest URL must be a valid https:// URL')
    return parsed.geturl()


def _fetch_manifest(url):
    safe_url = _validate_manifest_url(url)
    request = Request(
        safe_url,
        headers={
            'Accept': 'application/json',
            'User-Agent': 'Mailu-LD-UpdateCheck/1.0',
        },
    )
    with urlopen(request, timeout=FETCH_TIMEOUT_SECONDS) as response:
        raw = response.read(MAX_MANIFEST_BYTES + 1)
    if len(raw) > MAX_MANIFEST_BYTES:
        raise ValueError('Update manifest exceeds size limit')
    data = json.loads(raw.decode('utf-8'))
    if not isinstance(data, dict):
        raise ValueError('Update manifest must be a JSON object')
    return data


def _format_utc(timestamp):
    return datetime.fromtimestamp(timestamp, tz=timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')


def clear_cache():
    with _cache_lock:
        _cache['url'] = None
        _cache['fetched_at'] = 0.0
        _cache['result'] = None


def check_for_updates(config, force=False, fetcher=None):
    """Return update status dict for the configured main_ld manifest."""
    current_version = str(config.get('MAILU_VERSION') or 'unknown').strip()
    channel = str(config.get('LD_UPDATE_CHANNEL') or DEFAULT_CHANNEL).strip() or DEFAULT_CHANNEL
    repo_url = str(config.get('LD_REPO_URL') or DEFAULT_REPO_URL).strip() or DEFAULT_REPO_URL
    manifest_url = str(config.get('LD_UPDATE_MANIFEST_URL') or DEFAULT_MANIFEST_URL).strip() or DEFAULT_MANIFEST_URL
    enabled = _is_enabled(config.get('LD_UPDATE_CHECK', True))
    try:
        interval = max(60, int(config.get('LD_UPDATE_CHECK_INTERVAL', DEFAULT_INTERVAL_SECONDS)))
    except (TypeError, ValueError):
        interval = DEFAULT_INTERVAL_SECONDS

    base = {
        'enabled': enabled,
        'channel': channel,
        'repo_url': repo_url,
        'manifest_url': manifest_url,
        'current_version': current_version,
        'status': 'disabled',
        'update_available': False,
        'latest_version': '',
        'latest_tag': '',
        'release_name': '',
        'release_url': f'{repo_url.rstrip("/")}/releases',
        'release_body': '',
        'upstream_commit': '',
        'checked_at': '',
        'error': '',
    }
    if not enabled:
        return base

    now = time.time()
    if fetcher is None and not force:
        with _cache_lock:
            cached = _cache['result']
            if (
                cached is not None
                and _cache['url'] == manifest_url
                and (now - _cache['fetched_at']) < interval
            ):
                result = dict(cached)
                result['current_version'] = current_version
                if result['status'] in ('up_to_date', 'update_available'):
                    avail = _is_update_available(
                        current_version, result['latest_version'], result['latest_tag']
                    )
                    result['update_available'] = avail
                    result['status'] = 'update_available' if avail else 'up_to_date'
                return result

    fetch_fn = fetcher or _fetch_manifest
    result = dict(base)
    result['checked_at'] = _format_utc(now)
    try:
        manifest = fetch_fn(manifest_url)
        target_branch = str(manifest.get('target_commitish') or '').strip()
        if target_branch and target_branch != channel:
            raise ValueError(f'Manifest target branch mismatch: {target_branch}')
        latest_tag = str(manifest.get('tag_name') or '').strip()
        latest_version = str(manifest.get('version') or latest_tag).strip()
        if not latest_version and not latest_tag:
            raise ValueError('Manifest missing tag_name/version')
        release_url = str(manifest.get('html_url') or '').strip()
        if release_url and not release_url.startswith('https://'):
            release_url = base['release_url']
        avail = _is_update_available(current_version, latest_version, latest_tag)
        result.update({
            'status': 'update_available' if avail else 'up_to_date',
            'update_available': avail,
            'latest_version': latest_version,
            'latest_tag': latest_tag,
            'release_name': str(manifest.get('name') or latest_tag).strip(),
            'release_url': release_url or base['release_url'],
            'release_body': str(manifest.get('body') or '').strip(),
            'upstream_commit': str(manifest.get('upstream_commit') or '').strip(),
        })
    except (URLError, TimeoutError, OSError, ValueError, json.JSONDecodeError) as exc:
        result['status'] = 'error'
        result['error'] = str(exc)

    if fetcher is None:
        with _cache_lock:
            _cache['url'] = manifest_url
            _cache['fetched_at'] = now
            _cache['result'] = dict(result)
    return result
