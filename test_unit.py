#!/usr/bin/env python3
"""
单元测试
"""
import unittest
import json
import os
from app import app, load_data, save_data, validate_evaluation_scores

class TestApp(unittest.TestCase):
    def setUp(self):
        self.app = app.test_client()
        self.app.testing = True

    def test_health_check(self):
        """测试健康检查端点"""
        response = self.app.get('/health')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['status'], 'healthy')

    def test_validate_evaluation_scores_valid(self):
        """测试评价分数验证 - 有效分数"""
        scores = {
            'teacher_quality': 85,
            'teaching_attitude': 90,
            'teaching_content': 88,
            'teaching_method': 82,
            'teaching_effect': 87
        }
        valid, message = validate_evaluation_scores(scores)
        self.assertTrue(valid)
        self.assertIsNone(message)

    def test_validate_evaluation_scores_invalid_range(self):
        """测试评价分数验证 - 超出范围"""
        scores = {
            'teacher_quality': 150,  # 超出范围
            'teaching_attitude': 90,
            'teaching_content': 88,
            'teaching_method': 82,
            'teaching_effect': 87
        }
        valid, message = validate_evaluation_scores(scores)
        self.assertFalse(valid)
        self.assertIn('必须是0-100之间的数字', message)

    def test_validate_evaluation_scores_missing_field(self):
        """测试评价分数验证 - 缺少字段"""
        scores = {
            'teacher_quality': 85,
            'teaching_attitude': 90,
            # 缺少其他字段
        }
        valid, message = validate_evaluation_scores(scores)
        self.assertFalse(valid)
        self.assertIn('缺少字段', message)

    def test_load_data(self):
        """测试数据加载"""
        data = load_data()
        self.assertIsInstance(data, dict)
        self.assertIn('users', data)
        self.assertIn('assignments', data)

if __name__ == '__main__':
    unittest.main()