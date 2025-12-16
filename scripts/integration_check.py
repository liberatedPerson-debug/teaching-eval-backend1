import requests

BASE = 'http://localhost:8000'

def run():
    s = requests.Session()
    r = s.post(f'{BASE}/login', json={'username':'teacher1','password':'123456'})
    print('login teacher1', r.status_code, r.json())

    r = s.post(f'{BASE}/indicators', json={'name':'互动性','description':'课堂互动','weight':20})
    print('create indicator', r.status_code, r.json())

    r = s.post(f'{BASE}/templates', json={'name':'学生问卷','questions':[{'q':'是否认真','type':'rating'}]})
    print('create template', r.status_code, r.json())

    r = s.post(f'{BASE}/evaluation_tasks', json={'title':'期末评估','scope':'course','target_ids':[1],'templates_by_subject':{'student':1}})
    print('create task', r.status_code, r.json())

    # student submit tests
    s2 = requests.Session()
    r = s2.post(f'{BASE}/login', json={'username':'student1','password':'123456'})
    print('login student1', r.status_code, r.json())
    r = s2.post(f'{BASE}/courses/1/enroll')
    print('enroll', r.status_code, r.text)

    r = s2.post(f'{BASE}/evaluations', json={'course_id':1, 'scores':{'teacher_quality':80,'teaching_attitude':80,'teaching_content':80,'teaching_method':80,'teaching_effect':80}, 'duration':60})
    print('submit short duration', r.status_code, r.json())

    r = s2.post(f'{BASE}/evaluations', json={'course_id':1, 'scores':{'teacher_quality':50,'teaching_attitude':50,'teaching_content':50,'teaching_method':50,'teaching_effect':50}, 'duration':300})
    print('submit uniform answers', r.status_code, r.json())

if __name__ == '__main__':
    run()
