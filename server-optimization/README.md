# SiYuan 自部署优化：图片加速与 OSS 迁移方案

针对「小带宽（3-4Mbps）服务器自部署思源笔记」场景的完整优化方案：
图片加载从数秒降至毫秒级，服务器磁盘与带宽压力大幅下降。

## 架构概览

```
浏览器访问笔记
  ├─ 图片 → 阿里云 OSS + 公共读 Bucket（不受服务器带宽限制）
  ├─ 本地资产 → nginx/内核 Cache-Control（30 天浏览器缓存）
  └─ 敏感附件（证件 PDF 等）→ 保留本地，走思源登录鉴权
```

## 优化内容

### 1. 应用层缓存（本仓库 PR 改动）

`kernel/server/serve.go`：为不可变资产设置 `Cache-Control: private, max-age=2592000`。
详见提交 `cf042b9ad`。

### 2. nginx 层缓存（可选，与方案 1 二选一或叠加）

`nginx-siyuan-cache.conf`：对图片类请求加 30 天缓存头。

```bash
# 在站点配置的 location / 之前插入
# 备份原配置后 nginx -t && systemctl reload nginx
```

### 3. PicGo 插件对接阿里云 OSS

思源集市安装 `siyuan-plugin-picgo`，图床配置见
`picgo-config.example.json`（填入自己的 AccessKey）。

### 4. 存量图片批量迁移

`scripts/oss_migrate.py`：把 `data/assets/` 下的本地图片上传 OSS，
并批量替换 `.sy` 文档中的 `assets/xxx` 引用为 OSS URL。

```bash
# 迁移前务必备份
tar czf siyuan-backup-$(date +%Y%m%d).tar.gz -C /data siyuan

python3 oss_migrate.py   # 脚本内填入 Bucket/AccessKey 信息
```

其他脚本：
- `oss_check.py`：检查 OSS 对象数量与匿名访问状态
- `check_refs.py`：核对文档中残留的本地资产引用

## 注意事项

- **敏感文件不要放公共读 Bucket**：房产证、户口簿等证件类附件
  保留在本地（受思源登录鉴权保护）。如需云端备份，单独建私有 Bucket。
- **防盗链**：公共读 Bucket 建议配置 Referer 白名单（含 `uglyye.top`、
  允许空 Referer），注意手机端浏览器 Referer 差异。
- **AccessKey 安全**：RAM 子账号最小权限，密钥不要提交到仓库。
- **迁移可回滚**：全量备份数据目录后操作；插件批量上传可能因浏览器
  节流中断，服务端脚本迁移更可靠。

## 磁盘清理（附带收益）

```bash
docker builder prune -f   # 构建缓存，通常可回收数 GB
docker image prune -a -f  # 未使用镜像
apt-get clean && journalctl --vacuum-size=100M
```
