"""Fixed public-source checks; device secrets and push rules stay on the server."""
import datetime as dt
import json
import re
import urllib.request

BASE = 'https://ashare-pulse-alerts-20261206.office809785.chatgpt.site'
TZ = dt.timezone(dt.timedelta(hours=8))


def read(endpoint):
    # Endpoints and origin are fixed, never supplied by an issue, PR or URL input.
    request = urllib.request.Request(BASE + '/api/' + endpoint,
                                     headers={'User-Agent': 'ashare-monitor/1'})
    with urllib.request.urlopen(request, timeout=65) as response:
        value = json.load(response)
    observed = dt.datetime.fromisoformat(value['observedAt'].replace('Z', '+00:00'))
    age = (dt.datetime.now(dt.timezone.utc) - observed).total_seconds()
    if not -60 <= age < (3600 if endpoint == 'social' else 900):
        raise RuntimeError('Source observation time is stale')
    return value


def trading_window(now):
    minute = now.hour * 60 + now.minute
    if now.weekday() > 4 or not (570 <= minute <= 690 or 780 <= minute <= 900):
        return False
    with urllib.request.urlopen('https://qt.gtimg.cn/q=sh000001', timeout=15) as response:
        text = response.read().decode('gb18030')
    match = re.search(r'~(\d{14})~', text)
    return bool(match and match[1][:8] == now.strftime('%Y%m%d'))


def main():
    news = read('news')
    available = [x['name'] for x in news['sources'] if x['status'] == 'ok']
    print(json.dumps({'newsObservedAt': news['observedAt'], 'sourcesAvailable': available,
                      'deviceBound': news['notificationsConfigured'],
                      'sentThisCheck': news['sentThisCheck'], 'pushErrors': news['pushErrors']},
                     ensure_ascii=False))
    if not available or news['pushErrors']:
        raise RuntimeError('News sources or push delivery need attention')
    # Call during trading; discussions cache for 5 minutes, general hotlists for 30 minutes.
    if trading_window(dt.datetime.now(TZ)):
        social = read('social')
        weibo = social.get('weibo', {})
        print(json.dumps({'socialObservedAt': social['observedAt'],
                          'availablePlatforms': social['availablePlatforms'],
                          'weiboConfigured': weibo.get('configured', False),
                          'weiboStatus': weibo.get('status')}, ensure_ascii=False))
        if not social['availablePlatforms']:
            raise RuntimeError('All social sources are unavailable')
        if weibo.get('configured') and weibo.get('status') not in ('ok', 'partial'):
            raise RuntimeError('Configured Weibo connection needs attention')


if __name__ == '__main__':
    main()
