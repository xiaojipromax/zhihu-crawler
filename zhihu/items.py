# Define here the models for your scraped items
#
# See documentation in:
# https://docs.scrapy.org/en/latest/topics/items.html

import scrapy

import scrapy

class ZhihuItem(scrapy.Item):
    question_title = scrapy.Field()
    author_name = scrapy.Field()
    excerpt = scrapy.Field()
    vote_count = scrapy.Field()
