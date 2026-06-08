from scrapy_redis.spiders import RedisSpider
import scrapy,json
from ..items import ZhihuItem


class ExampleSpider(RedisSpider):
    name = "example"
    # allowed_domains = ["example.com"]
    # start_urls = ["https://www.zhihu.com/api/v3/feed/topstory/recommend"]
    redis_key = 'zhihu_key'
    # session_token 示例: https://www.zhihu.com/api/v3/feed/topstory/recommend?...&session_token=replace_me

    def parse(self, response):
        re=json.loads(response.text)
        for i in re['data']:
            target = i.get("target", {})
            # 跳过广告、非问答类内容
            if "question" not in target:
                continue
            question_title = target["question"]["title"]
            author_name = target["author"]["name"]
            excerpt = target["excerpt"]
            vote_count = target["voteup_count"]
            print(question_title,author_name,excerpt,vote_count)
            item = ZhihuItem()
            item["question_title"] = question_title
            item["author_name"] = author_name
            item["excerpt"] = excerpt
            item["vote_count"] = vote_count
            yield item

        last_id = re['data'][-1]['id']
        next_url = f"https://www.zhihu.com/api/v3/feed/topstory/recommend?action=down&ad_interval=-10&after_id={last_id}&desktop=true&end_offset={last_id}&page_number=4&session_token=replace_me"
        yield scrapy.Request(url=next_url,callback=self.parse)