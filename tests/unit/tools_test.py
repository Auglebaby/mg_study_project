import unittest
from unittest.mock import patch
from backend import tools


class AssistantTools(unittest.TestCase):
    def ask(self, text, role='guest'):
        return tools.run(None,'sample',role,text)

    def test_local(self):
        with patch.object(tools,'_http') as net:
            self.assertIn('时间',self.ask('现在几点')['answer'])
            self.assertIn('42',self.ask('计算 (5+2)*6')['answer'])
            self.assertIn('无法计算',self.ask('计算 1/0')['answer'])
            self.assertIn('3000',self.ask('3公里等于多少米')['answer'])
            self.assertIn('定位',self.ask('我的位置')['answer'])
            self.assertNotIn('proposal',self.ask('10分钟后提醒我复习'))
            self.assertEqual(self.ask('10分钟后提醒我复习','student')['proposal']['op'],'custom_reminder')
            self.assertNotIn('proposal',self.ask('9999999999999小时后提醒我','student'))
            self.assertIsNone(self.ask('查看活动 https://example.org/test'))
            self.assertIsNone(self.ask('搜索 〔隐藏〕'))
            net.assert_not_called()

    def test_public_sources(self):
        with patch.object(tools,'_search_provider',return_value=[dict(title='测试',url='https://example.org')]):
            self.assertIn('https://example.org',self.ask('搜索 国家介绍')['sources'][0])
        with patch.object(tools,'_http',return_value=('https://example.org','text/html','<html><title>测试</title><p>公开文档</p></html>')):
            self.assertIn('公开文档',self.ask('读取 https://example.org')['answer'])
        with patch.object(tools,'_cached_json',return_value=dict(place=dict(name='北京'),weather=dict(daily=dict(
            time=['a','b'],temperature_2m_min=[2,8],temperature_2m_max=[7,12],weather_code=[1,2])))):
            self.assertIn('8~12',self.ask('北京明天天气')['answer'])
            self.assertIn('暂无',self.ask('北京后天天气')['answer'])

    def test_local_only(self):
        with patch.object(tools,'env',return_value='1'),patch.object(tools.socket,'getaddrinfo') as dns:
            self.assertIn('离线',self.ask('读取 https://example.org')['answer'])
            dns.assert_not_called()
        with patch.object(tools.socket,'getaddrinfo',return_value=[(0,0,0,'',('127.0.0.1',443))]):
            with self.assertRaises(tools.ToolError):
                tools._safe_url('https://example.org')
