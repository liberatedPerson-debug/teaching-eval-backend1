import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from app import app


def run_checks():
    with app.test_client() as c:
        # teacher actions
        r = c.post('/login', json={'username':'teacher1','password':'123456'})
        print('teacher login', r.status_code, r.get_json())

        r = c.post('/indicators', json={'name':'互动性','description':'课堂互动','weight':20})
        print('create indicator', r.status_code, r.get_json())

        r = c.post('/templates', json={'name':'学生问卷','questions':[{'q':'是否认真','type':'rating'}]})
        print('create template', r.status_code, r.get_json())

        r = c.post('/evaluation_tasks', json={'title':'期末评估','scope':'course','target_ids':[1],'templates_by_subject':{'student':1}})
        print('create task', r.status_code, r.get_json())

        # student actions
        s = app.test_client()
        r = s.post('/login', json={'username':'student1','password':'123456'})
        print('student login', r.status_code, r.get_json())
        r = s.post('/courses/1/enroll')
        print('enroll', r.status_code, r.get_json() if r.data else r.data)

        r = s.post('/evaluations', json={'course_id':1, 'scores':{'teacher_quality':80,'teaching_attitude':80,'teaching_content':80,'teaching_method':80,'teaching_effect':80}, 'duration':60})
        print('submit short duration', r.status_code, r.get_json())

        r = s.post('/evaluations', json={'course_id':1, 'scores':{'teacher_quality':50,'teaching_attitude':50,'teaching_content':50,'teaching_method':50,'teaching_effect':50}, 'duration':300})
        print('submit uniform answers', r.status_code, r.get_json())


if __name__ == '__main__':
    run_checks()
