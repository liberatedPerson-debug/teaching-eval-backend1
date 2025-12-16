#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试新添加的功能
"""
import requests
import json

BASE_URL = 'http://localhost:8000'

def test_login():
    """测试登录功能"""
    print("测试登录功能...")
    response = requests.post(f'{BASE_URL}/login', json={
        'username': 'student1',
        'password': '123456'
    })
    print(f"登录响应: {response.status_code}")
    return response.cookies

def test_new_features(cookies):
    """测试新功能"""
    print("\n测试新功能..")

    # 测试用户管理
    print("1. 测试用户管理")
    response = requests.get(f'{BASE_URL}/users', cookies=cookies)
    print(f"获取用户列表: {response.status_code}")

    # 测试作业提交
    print("2. 测试作业提交")
    response = requests.post(f'{BASE_URL}/assignment_submissions', json={
        'assignment_id': 1,
        'content': '测试作业内容'
    }, cookies=cookies)
    print(f"提交作业: {response.status_code}")

    # 测试获取我的提交
    response = requests.get(f'{BASE_URL}/my_submissions', cookies=cookies)
    print(f"获取我的提交: {response.status_code}")

    # 测试考试问题
    print("3. 测试考试问题")
    response = requests.get(f'{BASE_URL}/exams/1/questions', cookies=cookies)
    print(f"获取考试问题: {response.status_code}")

    # 测试提交考试答案
    if response.status_code == 200:
        questions = response.json().get('questions', [])
        if questions:
            answers = {str(q['id']): '测试答案' for q in questions}
            response = requests.post(f'{BASE_URL}/exams/1/submit', json={
                'answers': answers
            }, cookies=cookies)
            print(f"提交考试答案: {response.status_code}")

    # 测试讨论
    print("4. 测试讨论")
    response = requests.post(f'{BASE_URL}/discussions', json={
        'title': '测试讨论',
        'content': '这是一个测试讨论内容'
    }, cookies=cookies)
    print(f"发布讨论: {response.status_code}")

    response = requests.get(f'{BASE_URL}/discussions', cookies=cookies)
    print(f"获取讨论列表: {response.status_code}")

    # 测试统计
    print("5. 测试统计")
    response = requests.get(f'{BASE_URL}/statistics', cookies=cookies)
    print(f"获取统计数据: {response.status_code}")

if __name__ == '__main__':
    try:
        cookies = test_login()
        test_new_features(cookies)
        print("\n测试完成")
    except Exception as e:
        print(f"测试失败: {e}")
