import requests
import sys
from datetime import datetime, timedelta

BASE = 'http://localhost:8000'


def login(session, username, password):
    r = session.post(f'{BASE}/login', json={'username': username, 'password': password})
    try:
        j = r.json()
    except Exception:
        print('登录返回非 JSON:', r.text)
        return False, None
    if r.ok and j.get('success'):
        print(f'登录成功: {username}')
        return True, j.get('user')
    print(f'登录失败: {username} ->', j)
    return False, j


def main():
    # teacher session
    ts = requests.Session()
    ok, _ = login(ts, 'teacher1', 'password')
    if not ok:
        print('Teacher 登录失败，停止测试')
        sys.exit(2)

    # create template
    tpl = {
        'name': 'E2E 模板',
        'description': '用于 E2E 测试',
        'questions': [
            {'type': 'rating', 'q': '教学态度'},
            {'type': 'rating', 'q': '教学内容'}
        ]
    }
    r = ts.post(f'{BASE}/templates', json=tpl)
    if not r.ok:
        print('创建模板失败', r.status_code, r.text)
        sys.exit(3)
    template = r.json()
    print('创建模板 ID:', template.get('id'))

    # create evaluation task for course 1
    start = datetime.now().isoformat()
    end = (datetime.now() + timedelta(days=1)).isoformat()
    task = {
        'title': 'E2E 任务',
        'scope': 'course',
        'target_ids': [1],
        'templates_by_subject': {"1": template.get('id')},
        'start_time': start,
        'end_time': end
    }
    r = ts.post(f'{BASE}/evaluation_tasks', json=task)
    if not r.ok:
        print('创建任务失败', r.status_code, r.text)
        sys.exit(4)
    task_obj = r.json()
    task_id = task_obj.get('id')
    print('创建任务 ID:', task_id)

    # start task
    r = ts.put(f'{BASE}/evaluation_tasks/{task_id}', json={'action': 'start'})
    if not r.ok:
        print('启动任务失败', r.status_code, r.text)
        sys.exit(5)
    print('任务已启动')

    # student session
    ss = requests.Session()
    ok, _ = login(ss, 'student1', 'password')
    if not ok:
        print('Student 登录失败，停止测试')
        sys.exit(6)

    # student GET tasks
    r = ss.get(f'{BASE}/evaluation_tasks')
    if not r.ok:
        print('学生获取任务失败', r.status_code, r.text)
        sys.exit(7)
    tasks = r.json()
    print('学生可见任务数量:', len(tasks))
    found = any(t.get('id') == task_id for t in tasks)
    if not found:
        print('学生无法看到刚才启动的任务，任务列表:', tasks)
        sys.exit(8)
    print('学生能看到任务')

    # student 提交答卷
    eval_payload = {
        'course_id': 1,
        'scores': {
            'teacher_quality': 90,
            'teaching_attitude': 90,
            'teaching_content': 90,
            'teaching_method': 90,
            'teaching_effect': 90
        },
        'comments': 'E2E 测试提交',
        'task_id': task_id,
        'duration': 400
    }
    r = ss.post(f'{BASE}/evaluations', json=eval_payload)
    if not r.ok:
        print('学生提交答卷失败', r.status_code, r.text)
        sys.exit(9)
    print('学生已提交答卷:', r.json().get('id'))

    # teacher 查看提交
    r = ts.get(f'{BASE}/evaluation_tasks/{task_id}/submissions')
    if not r.ok:
        print('教师查看提交失败', r.status_code, r.text)
        sys.exit(10)
    subs = r.json().get('submissions', [])
    print('任务提交数:', len(subs))
    if len(subs) == 0:
        print('没有发现提交，失败')
        sys.exit(11)
    print('E2E 流程成功')


if __name__ == '__main__':
    main()
