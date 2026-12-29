"""核对 .sy 文档中残留的本地 assets 引用：是否存在对应文件、是否遗漏迁移。

用法：按需修改 DATA/ASSETS 路径后 python3 check_refs.py
"""
import re, glob, os

DATA = '/data/siyuan/data'
ASSETS = DATA + '/assets'

refs = set()
for sy in glob.glob(DATA + '/**/*.sy', recursive=True):
    try:
        s = open(sy, encoding='utf-8').read()
    except Exception:
        continue
    if 'uglyye-assets' in s:  # 换成你的 OSS 域名关键字
        s = re.sub(r'https://your-bucket[^"\s\)]*', '', s)
    for m in re.findall(r'assets/([^"\s\)\]\\]{1,100})', s):
        refs.add(m)

local = set(os.listdir(ASSETS))
for r in sorted(refs):
    tag = 'OK(存在)' if r in local else 'MISSING(文件不存在)'
    print(tag, r)
print('total refs:', len(refs))
