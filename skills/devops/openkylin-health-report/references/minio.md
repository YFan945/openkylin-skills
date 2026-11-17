# 本次 MinIO 兼容配置

旧镜像无法下载时，从 [官方发行页](https://github.com/minio/minio/releases/tag/RELEASE.2025-07-23T15-54-02Z) 下载 `minio.linux-amd64.RELEASE.2025-07-23T15-54-02Z` 及校验文件。本次二进制 SHA-256：`eef6581f6509f43ece007a6f2eb4c5e3ce41498c8956e919a7ac7b4b170fa431`。

验证后将二进制命名为 `minio`，在同目录放置 Dockerfile：

```dockerfile
FROM busybox:1.35
COPY minio /usr/local/bin/minio
RUN chmod +x /usr/local/bin/minio
ENTRYPOINT ["/usr/local/bin/minio"]
```

```bash
sudo docker build -t local/minio:RELEASE.2025-07-23T15-54-02Z .
```

以下覆盖文件与官方 Compose 一起启动：

```yaml
services:
  minio:
    image: local/minio:RELEASE.2025-07-23T15-54-02Z
    healthcheck:
      test: ["CMD", "wget", "-q", "-O", "/dev/null", "http://localhost:18998/minio/health/live"]
      interval: 10s
      timeout: 5s
      retries: 5
```

保持官方命令、数据卷及认证配置。本配置只验证过 x86_64。MinIO 和 BusyBox 遵循各自许可证，不打包进技能。
