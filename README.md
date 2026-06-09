# zhihu-crawler

Scrapy-Redis 分布式知乎爬虫，三层下载器中间件链路。

## 架构

```
Scrapy Engine
    ↓
RandomUserAgentMiddleware (优先级 541)  — 随机 Chrome UA
    ↓
ProxyMiddleware          (优先级 540)  — 随机代理 IP
    ↓
CookieMiddleware         (优先级 539)  — 随机知乎 Cookie
    ↓
Downloader
```

三层各自独立、可插拔，搭配 Scrapy-Redis 实现多节点共享 URL 队列。

## 文件

| 文件 | 说明 |
|------|------|
| `zhihu/spiders/example.py` | 爬虫示例，定义抓取逻辑 |
| `zhihu/middlewares.py` | 三层中间件：UA / Proxy / Cookie |
| `zhihu/settings.py` | 配置文件，Redis/MySQL/中间件优先级 |
| `zhihu/pipelines.py` | Item 管道，入库逻辑 |
| `zhihu/items.py` | Item 定义 |
| `start.py` | 启动脚本 |

## 安装与运行

```bash
pip install scrapy scrapy-redis mysql-connector-python

# 单机模式（关闭 Redis 配置后）
scrapy crawl example

# 分布式模式（需先启动 Redis）
# 各节点执行：
scrapy crawl example
```

## 环境

- Python 3.8+
- Redis（分布式必需）
- MySQL（存储，或改用其他 Pipeline）

## 配置要点

- `settings.py` 中签名密钥、Cookie 已替换为 placeholder
- `middlewares.py` 中 `COOKIE_POOL` 需替换为真实 Cookie
- `PROXY_POOL` 在 `settings.py` 中配置，格式：`['http://host:port']` 或 `['http://user:pass@host:port']`
- MySQL 密码从环境变量 `MYSQL_PASSWORD` 读取

## 注意

- 爬虫数据（CSV）已删除，仓库只保留代码
- 仅供学习研究，请遵守平台 robots.txt 及使用协议
