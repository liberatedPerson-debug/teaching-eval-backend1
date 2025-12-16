import json
from app import app


def login(client, username, password):
    r = client.post('/login', json={'username': username, 'password': password})
    return r


def test_indicator_template_task_flow():
    with app.test_client() as c:
        # 登录为教师
        rv = login(c, 'teacher1', '123456')
        assert rv.status_code == 200

        # 创建指标
        r = c.post('/indicators', json={'name': '教学态度', 'description': '态度', 'weight': 20})
        assert r.status_code == 200
        ind = r.get_json()
        assert ind['name'] == '教学态度'

        # 创建模板
        tpl = c.post('/templates', json={'name': '学生问卷', 'questions': [{'q':'教学是否认真','type':'rating'}]})
        assert tpl.status_code == 200
        t = tpl.get_json()
        assert t['name'] == '学生问卷'

        # 创建评估任务
        task = c.post('/evaluation_tasks', json={'title': '期中评估', 'scope': 'course', 'target_ids': [1], 'templates_by_subject': {'student': t['id']}})
        assert task.status_code == 200
        task_j = task.get_json()
        assert task_j['title'] == '期中评估'


def test_evaluation_invalid_detection():
    with app.test_client() as c:
        # 登录为学生并选课
        rv = login(c, 'student1', '123456')
        assert rv.status_code == 200
        enroll = c.post('/courses/1/enroll')
        assert enroll.status_code in (200, 400)  # 如果已选可能返回400

        # 提交时长过短的评价
        ev = c.post('/evaluations', json={'course_id': 1, 'scores': {'teacher_quality': 80, 'teaching_attitude': 80, 'teaching_content': 80, 'teaching_method': 80, 'teaching_effect':80}, 'duration': 60})
        assert ev.status_code == 200
        ejson = ev.get_json()
        assert ejson['is_valid'] is False
        assert ejson['invalid_reason'] == 'duration_too_short'

        # 提交时长正常但统一答题
        ev2 = c.post('/evaluations', json={'course_id': 1, 'scores': {'teacher_quality': 50, 'teaching_attitude': 50, 'teaching_content': 50, 'teaching_method': 50, 'teaching_effect':50}, 'duration': 300})
        assert ev2.status_code == 200
        e2 = ev2.get_json()
        assert e2['is_valid'] is False
        assert e2['invalid_reason'] == 'uniform_answers'
