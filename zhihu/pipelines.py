# # Define your item pipelines here
# #
# # Don't forget to add your pipeline to the ITEM_PIPELINES setting
# # See: https://docs.scrapy.org/en/latest/topics/item-pipeline.html
#
#
# # useful for handling different item types with a single interface
# from itemadapter import ItemAdapter
#
#
#
# import csv
# import os
# class ZhihuCsvPipeline:
#     def open_spider(self, spider):
#         # 定义CSV文件路径，自动创建在项目根目录
#         self.csv_path = os.path.join(os.getcwd(),"zhihu_feed_data.csv")
#         # 定义表头
#         self.fieldnames = ["问题标题","作者名称", "回答摘要", "点赞数量"]
#         # 以追加模式打开，utf-8-sig编码保证Excel打开不乱码
#         self.file = open(self.csv_path,"a", encoding="utf-8-sig", newline="")
#         # 创建CSV写入器
#         self.writer = csv.DictWriter( self.file,fieldnames=self.fieldnames)
#
#         # 如果文件是空的，先写入表头（避免重复写表头）
#         if os.path.getsize(self.csv_path) == 0: self.writer.writeheader()
#
#     def process_item(self, item,
#                      spider):
#         # 把item的内容对应到表头，写入CSV
#         self.writer.writerow({
#             "问题标题": item["question_title"],
#             "作者名称": item["author_name"],
#             "回答摘要": item["excerpt"],
#             "点赞数量": item["vote_count"]
#         })
#         # 强制刷新到磁盘，避免缓存丢失，分批写入实时保存
#         self.file.flush()
#         return item
#
#     def close_spider(self, spider):
#         # 爬虫结束自动关闭文件
#         self.file.close()
# Define your item pipelines here
#
# Don't forget to add your pipeline to the ITEM_PIPELINES setting
# See: https://docs.scrapy.org/en/latest/topics/item-pipeline.html

# useful for handling different item types with a single interface
from itemadapter import ItemAdapter
import csv
import os
import hashlib
import redis
from scrapy.utils.project import get_project_settings

# 1. 内容指纹去重管道（Redis 全局去重，分布式通用）
class ContentDeduplicatePipeline:
    def __init__(self):
        settings = get_project_settings()
        self.redis_client = redis.Redis(
            host=settings.get("REDIS_HOST", "127.0.0.1"),
            port=settings.get("REDIS_PORT", 6379),
            decode_responses=True
        )
        self.redis_key = "zhihu:content:fingerprint"

    def process_item(self, item, spider):
        # 生成内容指纹：用 标题+摘要 做唯一标识
        content = item.get("question_title", "") + item.get("excerpt", "")
        if not content:
            return None

        # MD5 指纹
        finger = hashlib.md5(content.encode("utf-8")).hexdigest()

        # 判断是否重复
        if self.redis_client.sismember(self.redis_key, finger):
            spider.logger.info(f"内容重复，丢弃：{item.get('question_title')}")
            return None

        # 不重复 → 存入指纹
        self.redis_client.sadd(self.redis_key, finger)
        return item

# 2. 你原来的 CSV 保存管道（完全保留，不动逻辑）
class ZhihuCsvPipeline:
    def open_spider(self, spider):
        self.csv_path = os.path.join(os.getcwd(), "zhihu_feed_data.csv")
        self.fieldnames = ["问题标题", "作者名称", "回答摘要", "点赞数量"]
        self.file = open(self.csv_path, "a", encoding="utf-8-sig", newline="")
        self.writer = csv.DictWriter(self.file, fieldnames=self.fieldnames)

        if os.path.getsize(self.csv_path) == 0:
            self.writer.writeheader()

    def process_item(self, item, spider):
        self.writer.writerow({
            "问题标题": item["question_title"],
            "作者名称": item["author_name"],
            "回答摘要": item["excerpt"],
            "点赞数量": item["vote_count"]
        })
        self.file.flush()
        return item

    def close_spider(self, spider):
        self.file.close()


# 3. MySQL 保存管道
import pymysql
from scrapy.utils.project import get_project_settings


class MySQLPipeline:
    """数据写入 MySQL"""

    def open_spider(self, spider):
        settings = get_project_settings()
        self.conn = pymysql.connect(
            host=settings.get("MYSQL_HOST", "127.0.0.1"),
            port=settings.getint("MYSQL_PORT", 3306),
            user=settings.get("MYSQL_USER", "root"),
            password=settings.get("MYSQL_PASSWORD", "root"),
            database=settings.get("MYSQL_DB", "zhihu"),
            charset="utf8mb4",
        )
        self.cursor = self.conn.cursor()
        # 自动建表
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS zhihu_data (
                id INT AUTO_INCREMENT PRIMARY KEY,
                question_title VARCHAR(500),
                author_name VARCHAR(100),
                excerpt TEXT,
                vote_count INT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)
        self.conn.commit()
        spider.logger.info("MySQL 连接成功")

    def process_item(self, item, spider):
        self.cursor.execute(
            "INSERT INTO zhihu_data (question_title, author_name, excerpt, vote_count) VALUES (%s, %s, %s, %s)",
            (item["question_title"], item["author_name"], item["excerpt"], item["vote_count"]),
        )
        self.conn.commit()
        return item

    def close_spider(self, spider):
        self.cursor.close()
        self.conn.close()