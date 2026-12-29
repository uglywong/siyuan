"""检查 OSS Bucket 状态：对象数量、匿名访问（公共读）、防盗链拦截情况。

用法：填写配置后 python3 oss_check.py
"""
import urllib.request, urllib.error, hashlib, hmac, base64, time, re

# ===== 配置 =====
HOST = 'your-bucket.oss-cn-shanghai.aliyuncs.com'
AK = 'YOUR_ACCESS_KEY_ID'
SK = 'YOUR_ACCESS_KEY_SECRET'
# ================

def signed_list():
    d = time.strftime('%a, %d %b %Y %H:%M:%S GMT', time.gmtime())
    sig = base64.b64encode(hmac.new(SK.encode(), ('GET\n\n\n%s\n/%s/' % (d, HOST.split('.')[0])).encode(), hashlib.sha1).digest()).decode()
    req = urllib.request.Request('https://%s/' % HOST, headers={'Date': d, 'Authorization': 'OSS %s:%s' % (AK, sig)})
    return urllib.request.urlopen(req).read().decode()

xml = signed_list()
keys = re.findall(r'<Key>(.*?)</Key>', xml)
print('objects:', len(keys), keys[:5])

if keys:
    url = 'https://%s/%s' % (HOST, keys[0])
    for desc, hdr in [('no referer', {}), ('referer allowed-domain', {'Referer': 'https://your-domain.com/'}), ('referer other', {'Referer': 'https://baidu.com/'})]:
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers=hdr))
            print(desc, '->', r.status)
        except urllib.error.HTTPError as e:
            print(desc, '-> BLOCKED', e.code)
