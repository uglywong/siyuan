"""批量迁移思源本地资产图片到阿里云 OSS，并替换 .sy 文档引用。

用法：
  1. 填写下方 HOST/AK/SK/BUCKET/路径配置
  2. 务必先全量备份数据目录：tar czf backup.tar.gz -C /data siyuan
  3. python3 oss_migrate.py
  4. 迁移后重启思源：docker restart siyuan

注意：仅处理图片类文件；敏感附件（PDF 等）建议保留本地。
"""
import hashlib, hmac, base64, time, urllib.request, re, os, glob

# ===== 配置 =====
HOST = 'your-bucket.oss-cn-shanghai.aliyuncs.com'
AK = 'YOUR_ACCESS_KEY_ID'
SK = 'YOUR_ACCESS_KEY_SECRET'
BUCKET = 'your-bucket-name'
ASSETS = '/data/siyuan/data/assets'
DATA = '/data/siyuan/data'
URLBASE = 'https://%s/siyuan/' % HOST
# ================

CT = {'.png':'image/png','.jpg':'image/jpeg','.jpeg':'image/jpeg','.gif':'image/gif','.webp':'image/webp',
      '.svg':'image/svg+xml','.ico':'image/x-icon','.bmp':'image/bmp','.avif':'image/avif'}

def sign(method, key, ctype=''):
    d = time.strftime('%a, %d %b %Y %H:%M:%S GMT', time.gmtime())
    res = '/%s/%s' % (BUCKET, key)
    sig = base64.b64encode(hmac.new(SK.encode(), ('%s\n\n%s\n%s\n%s' % (method, ctype, d, res)).encode(), hashlib.sha1).digest()).decode()
    return d, 'OSS %s:%s' % (AK, sig)

def list_existing():
    d, auth = sign('GET', '')
    req = urllib.request.Request('https://%s/' % HOST, headers={'Date': d, 'Authorization': auth})
    xml = urllib.request.urlopen(req).read().decode()
    return set(re.findall(r'<Key>(.*?)</Key>', xml))

existing = list_existing()
print('already on OSS:', len(existing))

IMG = re.compile(r'\.(png|jpe?g|gif|webp|svg|ico|bmp|avif)$', re.I)
uploaded, failed = 0, []
for f in sorted(os.listdir(ASSETS)):
    p = os.path.join(ASSETS, f)
    if not os.path.isfile(p) or not IMG.search(f):
        continue
    key = 'siyuan/%s' % f
    if key in existing:
        continue
    ext = os.path.splitext(f)[1].lower()
    ctype = CT.get(ext, 'application/octet-stream')
    body = open(p, 'rb').read()
    d, auth = sign('PUT', key, ctype)
    req = urllib.request.Request('https://%s/%s' % (HOST, key), data=body, method='PUT',
        headers={'Date': d, 'Authorization': auth, 'Content-Type': ctype})
    try:
        urllib.request.urlopen(req)
        uploaded += 1
    except Exception as e:
        failed.append((f, str(e)[:80]))
print('uploaded:', uploaded, 'failed:', len(failed))
for f, e in failed[:10]:
    print('  FAIL', f, e)

# 替换 .sy 文档中的 assets/xxx 引用为 OSS URL
total_repl, files_changed = 0, 0
all_local = set(f for f in os.listdir(ASSETS) if os.path.isfile(os.path.join(ASSETS, f)) and IMG.search(f))
for sy in glob.glob(DATA + '/**/*.sy', recursive=True):
    try:
        s = open(sy, encoding='utf-8').read()
    except Exception:
        continue
    cnt = 0
    for f in all_local:
        tok = 'assets/%s' % f
        if tok in s:
            cnt += s.count(tok)
            s = s.replace(tok, URLBASE + f)
    if cnt:
        open(sy, 'w', encoding='utf-8').write(s)
        total_repl += cnt
        files_changed += 1
print('docs changed:', files_changed, 'references replaced:', total_repl)
