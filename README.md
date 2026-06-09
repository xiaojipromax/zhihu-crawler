# zhihu-crawler

Scrapy-Redis 知乎推荐页爬虫，Redis 做队列，支持分布式多节点抓取。

## 运行方式

需要开三个终端窗口：

```bash
# 终端 1：启动 Redis 服务
redis-server

# 终端 2：启动爬虫（阻塞等待任务）
python start.py
# 或者直接
scrapy crawl example

# 终端 3：推一条 URL 到队列，爬虫立刻开始抓取
redis-cli lpush zhihu_key "https://www.zhihu.com/api/v3/feed/topstory/recommend?action=down&ad_interval=-10&after_id=0&desktop=true&page_number=4&session_token=你的token"
```

`lpush` 之后爬虫就会从 Redis 拿到 URL 开始抓，每翻一页自动把下一页链接塞回队列，循环直到没数据。

## 架构

```
redis-cli lpush URL
    ↓
Redis 队列 (zhihu_key)
    ↓
Scrapy Scheduler (scrapy_redis)
    ↓
RandomUserAgentMiddleware (541)  — 随机 Chrome UA
    ↓
ProxyMiddleware          (540)  — 随机代理 IP
    ↓
CookieMiddleware         (539)  — 随机知乎 Cookie
    ↓
Downloader
    ↓
Pipeline: 去重 → CSV → MySQL
```

## 文件

| 文件 | 说明 |
|------|------|
| `zhihu/spiders/example.py` | RedisSpider，监听 `zhihu_key`，抓推荐页 |
| `zhihu/middlewares.py` | 三层中间件：UA / Proxy / Cookie |
| `zhihu/settings.py` | Redis 队列、MySQL、中间件优先级配置 |
| `zhihu/pipelines.py` | 三条管道：去重 → CSV 导出 → MySQL 入库 |
| `zhihu/items.py` | Item 定义（question_title, author_name, excerpt, vote_count） |
| `start.py` | `scrapy crawl example` 的 Python 入口 |

## 安装

```bash
pip install scrapy scrapy-redis mysql-connector-python
```

## 环境

- Python 3.8+
- Redis（队列 + 去重）
- MySQL（可选，不装就关掉 MySQLPipeline）

## 需要你自己填的参数

以下参数不固定，需要从你自己的浏览器拿：

**session_token**（lpush 的 URL 里）
浏览器登录知乎 → DevTools → Application → Cookies → 找 `session_token`，替换 URL 里的 `你的token` 部分。示例格式：`session_token=abc123def456...`

**COOKIE_POOL**（middlewares.py）
同上，把 `_zap`、`z_c0`、`SESSIONID`、`BEC` 这几个关键 Cookie 从浏览器复制出来填入。

**x-zse-96 / x-zst-81**（settings.py）
知乎接口签名密钥，需要逆向获取，当前已替换为 placeholder。

**代理池**（settings.py 的 PROXY_POOL）
```python
PROXY_POOL = [
    'http://127.0.0.1:7890',                    # 不带认证
    'http://user:pass@proxy.example.com:8080',   # 带认证
]
```

**MySQL 密码** — 通过环境变量 `MYSQL_PASSWORD` 设置，默认空。

## 注意

- 爬虫数据（CSV）已删除，仓库只保留代码
- 仅供学习研究，请遵守平台使用协议
