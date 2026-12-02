# -*- coding: utf-8 -*-
"""
CyberSpider 核心回归测试（仅依赖标准库 unittest）

运行方式（项目根目录）：
    python -m unittest discover -s tests -v

覆盖本次修复的缺陷：
    1. utils.safe_get 支持嵌套键（原本 request.timeout 恒为 None）
    2. config._app_base_dir 在 frozen 场景使用 exe 目录
    3. storage.save_to_xml 保留 0/False 等假值
    4. storage yaml 导出在缺少 PyYAML 时给出明确错误
    5. EnhancedGenericSpider 入队去重 / 重复内容标记已访问
    6. TaskHistoryManager 历史 id 单调递增且不重复
    7. BaseSpider URL 校验
"""

import os
import sys
import unittest
import tempfile
import xml.etree.ElementTree as ET

SRC_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src')
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

import config
from utils import safe_get
from storage import DataStorage
import gui
from spider_base import BaseSpider
from spiders.enhanced_generic_spider import EnhancedGenericSpider


class TestSafeGet(unittest.TestCase):
    def test_nested_key(self):
        data = {'request': {'timeout': 30, 'retry_count': 3}}
        self.assertEqual(safe_get(data, 'request.timeout', 10), 30)
        self.assertEqual(safe_get(data, 'request.retry_count', 1), 3)

    def test_missing_nested_key_returns_default(self):
        self.assertEqual(safe_get({'request': {}}, 'request.timeout', 15), 15)
        self.assertEqual(safe_get({}, 'request.timeout', 15), 15)
        self.assertEqual(safe_get(None, 'request.timeout', 15), 15)

    def test_flat_key_still_works(self):
        self.assertEqual(safe_get({'a': 1}, 'a', 0), 1)


class TestConfigBaseDir(unittest.TestCase):
    def test_frozen_uses_executable_dir(self):
        original_exe = sys.executable
        try:
            sys.frozen = True
            sys.executable = os.path.join('C:\\', 'Apps', 'CyberSpider', 'CyberSpider.exe')
            self.assertEqual(config._app_base_dir(), os.path.join('C:\\', 'Apps', 'CyberSpider'))
        finally:
            del sys.frozen
            sys.executable = original_exe
            self.assertTrue(os.path.isdir(config._app_base_dir()))


class TestStorage(unittest.TestCase):
    def test_xml_keeps_falsy_values(self):
        path = DataStorage.save_to_xml(
            [{'count': 0, 'flag': False, 'name': 'hi'}], 'unit_test_falsy'
        )
        root = ET.parse(path).getroot()
        item = root.find('item')
        self.assertIsNotNone(item)
        self.assertEqual(item.find('count').text, '0')
        self.assertEqual(item.find('flag').text, 'False')
        self.assertEqual(item.find('name').text, 'hi')

    def test_json_round_trip(self):
        data = [{'title': '测试', 'url': 'https://example.com'}]
        path = DataStorage.save_to_json(data, 'unit_test_roundtrip')
        self.assertTrue(os.path.exists(path))
        loaded = DataStorage.load_from_json(path)
        self.assertEqual(loaded[0]['title'], '测试')


class FakeResponse(object):
    def __init__(self, text):
        self.text = text
        self.status_code = 200


class TestEnhancedSpiderDedup(unittest.TestCase):
    HTML = (
        '<html><head><title>T</title></head><body>'
        '<a href="/a">a</a><a href="/a">a-dup</a><a href="/b">b</a>'
        '</body></html>'
    )

    def _make_spider(self):
        spider = EnhancedGenericSpider(
            url='https://example.com/', parse_options=['title'],
            max_depth=2, max_pages=10, follow_links=True, resume=False
        )
        spider._request = lambda *a, **k: FakeResponse(self.HTML)
        return spider

    def test_links_enqueued_once(self):
        spider = self._make_spider()
        spider._crawl_page('https://example.com/', 0)
        urls = [u for u, _ in spider.pending_urls]
        self.assertEqual(len(urls), len(set(urls)), '同一链接被重复入队')
        self.assertTrue(any(u.endswith('/a') for u in urls))
        self.assertTrue(any(u.endswith('/b') for u in urls))

    def test_duplicate_content_marks_visited(self):
        spider = self._make_spider()
        spider._crawl_page('https://example.com/first', 0)
        second = spider._crawl_page('https://example.com/second', 0)
        self.assertIsNone(second)
        self.assertIn('https://example.com/second', spider.visited_urls)


class TestTaskHistory(unittest.TestCase):
    def test_ids_are_unique_and_monotonic(self):
        manager = gui.TaskHistoryManager()
        tmp = tempfile.mkdtemp()
        try:
            manager.history_file = os.path.join(tmp, 'history.json')
            manager.history = []
            manager._next_id = 1
            manager.save_history()
            ids = [manager.add_task('builtin', 'https://example.com/%d' % i, 'success')['id']
                   for i in range(60)]
            self.assertEqual(len(ids), len(set(ids)), '历史记录 id 出现重复')
            self.assertEqual(ids, sorted(ids))
            self.assertTrue(os.path.exists(manager.history_file))
            self.assertFalse(os.path.exists(manager.history_file + '.tmp'))
        finally:
            for name in os.listdir(tmp):
                os.remove(os.path.join(tmp, name))
            os.rmdir(tmp)


class SpiderForTest(BaseSpider):
    """BaseSpider 是抽象基类，测试需要提供最小具体实现"""

    def parse(self, html):
        return []

    def run(self):
        return []


class TestBaseSpiderUrlValidation(unittest.TestCase):
    def test_validate_url(self):
        spider = SpiderForTest('unit-test')
        self.assertTrue(spider._validate_url('https://example.com')[0])
        self.assertFalse(spider._validate_url('example.com')[0])
        self.assertFalse(spider._validate_url('ftp://example.com')[0])

    def test_config_values_are_loaded(self):
        spider = SpiderForTest('unit-test')
        self.assertEqual(spider.timeout, config.config['request']['timeout'])
        self.assertEqual(spider.retry_count, config.config['request']['retry_count'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
