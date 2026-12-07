"""Publish public data only. Browsers read the resulting same-origin files."""
import datetime as dt
import json
from pathlib import Path
import shutil
import time
import urllib.error
import urllib.request
from monitor import BASE, trading_window, TZ

MAIN = 'https://ashare-daily-review-sylvia-20261206.office809785.chatgpt.site'
PUBLISHED = 'https://2306493348-byte.github.io/ashare-monitor/data.json'
MARKET_KEYS = ('daily', 'boards', 'indices', 'limits', 'sector_stats')
FIELDS = {
    'daily': ('date', 'collectedAt', 'volume', 'amount', 'upVolume', 'upAmount',
              'upVolumeShare', 'upAmountShare', 'mainNet', 'positiveNet', 'negativeNet',
              'upCount', 'downCount', 'flatCount', 'limitCount', 'limitDownCount',
              'brokenCount', 'maxConsecutive', 'universe', 'traded', 'inactive'),
    'boards': ('date', 'kind', 'code', 'name', 'change', 'mainNet', 'amount'),
    'indices': ('date', 'symbol', 'name', 'close', 'change', 'sourceAt', 'provider'),
    'limits': ('date', 'code', 'name', 'change', 'industry', 'consecutive'),
    'sector_stats': ('date', 'code', 'name', 'volume', 'upVolume', 'upVolumeShare',
                     'memberCount', 'sourceUrl'),
}


def pick(row, fields):
    return {key: row.get(key) for key in fields}


def read(url):
    separator = '&' if '?' in url else '?'
    request = urllib.request.Request(url + separator + '_sync=' + str(time.time_ns()),
                                     headers={'User-Agent': 'Mozilla/5.0', 'Cache-Control': 'no-cache, no-store'})
    with urllib.request.urlopen(request, timeout=65) as response:
        return json.load(response)


def market_snapshot(value):
    queries = value.get('queries', {})
    result = {key: [pick(row, FIELDS[key]) for row in queries.get(key, {}).get('rows', [])]
              for key in MARKET_KEYS}
    if not result['daily']:
        raise ValueError('No verified market records')
    for row in result['daily']:
        if not row.get('date') or row.get('volume', -1) < 0 or row.get('amount', -1) < 0:
            raise ValueError('Invalid market record')
        for field in ('upVolumeShare', 'upAmountShare'):
            if not 0 <= row.get(field, -1) <= 1:
                raise ValueError('Invalid market participation')
    return result


def social_refresh_due(social, now):
    if social is None:
        return True
    observed = social.get('weibo', {}).get('observedAt') or social.get('hotlistObservedAt')
    try:
        source_time = dt.datetime.fromisoformat(observed.replace('Z', '+00:00'))
        stale = (now - source_time).total_seconds() >= 1800
    except (AttributeError, TypeError, ValueError):
        stale = True
    return stale and trading_window(now)


def main():
    old = {}
    try:
        old = read(PUBLISHED)
    except (urllib.error.URLError, ValueError, TimeoutError):
        pass  # Expected on the first publication.
    warnings = []
    try:
        market = market_snapshot(read(MAIN + '/api/snapshot'))
    except Exception:
        if not old.get('market', {}).get('daily'):
            raise
        market = old['market']
        warnings.append('行情同步失败，保留标注日期的上次有效记录。')
    try:
        news = read(BASE + '/api/news')
    except Exception:
        if not old.get('news'):
            raise
        news = old['news']
        warnings.append('新闻同步失败，显示上次采集时间，不把旧数据当作最新。')
    social = old.get('social')
    if social_refresh_due(social, dt.datetime.now(TZ)):
        try:
            raw = read(BASE + '/api/social')
            wb = raw.get('weibo', {})
            fields = ('title', 'excerpt', 'url', 'publishedAt', 'observedAt',
                      'likes', 'comments', 'reposts', 'topics')
            social = {'weibo': {key: wb.get(key) for key in
                               ('configured', 'status', 'observedAt', 'message', 'channels')},
                      'posts': [{key: row.get(key) for key in fields} for row in wb.get('posts', [])],
                      'platforms': [pick(row, ('id', 'name', 'status', 'kind', 'url',
                                              'observedAt', 'total', 'matches', 'heatScore'))
                                    for row in raw.get('platforms', [])],
                      'hotlistObservedAt': raw.get('hotlistObservedAt')}
            if wb.get('configured') and wb.get('status') not in ('ok', 'partial'):
                warnings.append('微博只读连接暂不可用，请核对讨论区状态与实际采集时间。')
        except Exception:
            if social is None:
                social = {'weibo': {'status': 'unavailable', 'configured': False}, 'posts': []}
            warnings.append('社媒同步失败，未成功的来源不按热度零计算。')
    # Explicit allowlist: no session, device address, invite, identity or environment data.
    news_public = pick(news, ('observedAt', 'notificationsConfigured', 'threshold', 'policy'))
    news_public['items'] = [pick(row, ('title', 'url', 'publishedAt', 'source', 'score', 'reason'))
                            for row in news.get('items', [])]
    news_public['sources'] = [pick(row, ('name', 'url', 'status', 'observedAt'))
                              for row in news.get('sources', [])]
    result = {'schemaVersion': 1, 'publishedAt': dt.datetime.now(dt.timezone.utc).isoformat(),
              'market': market, 'social': social, 'news': news_public, 'warnings': warnings}
    target = Path('public')
    target.mkdir(exist_ok=True)
    source = Path('web/index.html') if Path('web/index.html').exists() else Path('index.html')
    shutil.copyfile(source, target / 'index.html')
    for name in ('manifest.webmanifest', 'icon-180.png', 'icon-192.png', 'icon-512.png'):
        shutil.copyfile(source.parent / name, target / name)
    (target / 'data.json').write_text(json.dumps(result, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print(json.dumps({'publicSnapshotWritten': True, 'marketRecords': len(market['daily']),
                      'weiboSample': len(social.get('posts', [])),
                      'newsObservedAt': news_public['observedAt'],
                      'deviceBound': bool(news_public['notificationsConfigured']),
                      'warnings': warnings}, ensure_ascii=False))


if __name__ == '__main__':
    main()
