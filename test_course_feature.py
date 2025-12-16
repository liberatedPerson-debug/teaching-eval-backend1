#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试课程功能
"""
import requests
import json

BASE_URL = 'http://localhost:8000'

def test_course_feature():
    """测试课程功能"""
    print("测试课程功能...")

    # 教师登录
    print("1. 教师登录")
    response = requests.post(f'{BASE_URL}/login', json={
        'username': 'teacher1',
        'password': '123456'
    })
    teacher_cookies = response.cookies
    print(f"教师登录: {response.status_code}")

    # 创建课程
    print("2. 创建课程")
    response = requests.post(f'{BASE_URL}/courses', json={
        'name': '测试课程',
            'description': '这是一个测试课程',
        'schedule': '周二 10:00-11:30'
    }, cookies=teacher_cookies)
    print(f"创建课程: {response.status_code}")

    # 获取课程列表
    print("3. 获取课程列表")
    response = requests.get(f'{BASE_URL}/courses', cookies=teacher_cookies)
    print(f"获取课程列表: {response.status_code}")
    if response.status_code == 200:
        courses = response.json()
        print(f"课程数量: {len(courses)}")

    # 学生登录
    print("4. 学生登录")
    response = requests.post(f'{BASE_URL}/login', json={
        'username': 'student1',
        'password': '123456'
    })
    student_cookies = response.cookies
    print(f"学生登录: {response.status_code}")

    # 获取可选课程
    print("5. 获取可选课程")
    response = requests.get(f'{BASE_URL}/available_courses', cookies=student_cookies)
    print(f"获取可选课程 {response.status_code}")
    if response.status_code == 200:
        available_courses = response.json()
        print(f"可选课程数 {len(available_courses)}")

        if available_courses:
            course_id = available_courses[0]['id']

            # 选课
            print("6. 选课")
            response = requests.post(f'{BASE_URL}/courses/{course_id}/enroll', cookies=student_cookies)
            print(f"选课: {response.status_code}")

            # 获取已选课程
            print("7. 获取已选课程")
            response = requests.get(f'{BASE_URL}/courses', cookies=student_cookies)
            print(f"获取已选课程 {response.status_code}")
            if response.status_code == 200:
                enrolled_courses = response.json()
                print(f"已选课程数 {len(enrolled_courses)}")

            # 发布作业（教师）
            print("8. 发布作业")
            response = requests.post(f'{BASE_URL}/assignments', json={
                'course_id': course_id,
                'title': '课程作业',
                'content': '完成课后练习',
                'due_date': '2024-12-20T23:59:59'
            }, cookies=teacher_cookies)
            print(f"发布作业: {response.status_code}")

            # 获取作业（学生）
            print("9. 获取作业")
            response = requests.get(f'{BASE_URL}/assignments', cookies=student_cookies)
            print(f"获取作业: {response.status_code}")
            if response.status_code == 200:
                assignments = response.json()
                print(f"作业数量: {len(assignments)}")

            # 发布考试（教师）
            print("10. 发布考试")
            response = requests.post(f'{BASE_URL}/exams', json={
                'course_id': course_id,
                'title': '课程考试',
                'content': '期中考试',
                'exam_date': '2024-12-25T09:00:00'
            }, cookies=teacher_cookies)
            print(f"发布考试: {response.status_code}")

            # 获取考试（学生）
            print("11. 获取考试")
            response = requests.get(f'{BASE_URL}/exams', cookies=student_cookies)
            print(f"获取考试: {response.status_code}")
            if response.status_code == 200:
                exams = response.json()
                print(f"考试数量: {len(exams)}")

    print("课程功能测试完成")

if __name__ == '__main__':
    try:
        test_course_feature()
    except Exception as e:
        print(f"测试失败: {e}")
