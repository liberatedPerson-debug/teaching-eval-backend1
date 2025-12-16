from flask import Flask, request, jsonify, session, send_from_directory
from flask_cors import CORS
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
import numpy as np
import json
import os
import logging
from datetime import datetime
from config import Config

# Import blueprints
from blueprints.users import users_bp
from blueprints.auth import auth_bp
from blueprints.evaluation_admin import evaluation_admin_bp
from blueprints.rbac import rbac_bp

app = Flask(__name__)
app.config.from_object(Config)

# 初始化扩展
CORS(app, supports_credentials=True, origins=app.config['CORS_ORIGINS'], 
     allow_headers=app.config['CORS_HEADERS'], methods=app.config['CORS_METHODS'])

# 注册蓝图
app.register_blueprint(users_bp)
app.register_blueprint(auth_bp)
app.register_blueprint(evaluation_admin_bp)
app.register_blueprint(rbac_bp)

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

DATA_FILE = app.config['DATA_FILE']

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {
        "users": [],
        "assignments": [],
        "notices": [],
        "exams": [],
        "grades": [],
        "evaluations": [],
        "feedback": []
    }

def save_data(data):
    try:
        with open(DATA_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        logger.info("数据保存成功")
    except Exception as e:
        logger.error(f"数据保存失败: {str(e)}")
        raise

def validate_file_extension(filename):
    """验证文件扩展名"""
    if '.' not in filename:
        return False
    ext = filename.rsplit('.', 1)[1].lower()
    return ext in app.config['ALLOWED_EXTENSIONS']

def validate_evaluation_scores(scores):
    """验证评价分数"""
    required_fields = ['teacher_quality', 'teaching_attitude', 'teaching_content', 'teaching_method', 'teaching_effect']
    for field in required_fields:
        if field not in scores:
            return False, f"缺少字段: {field}"
        if not isinstance(scores[field], (int, float)) or not (0 <= scores[field] <= 100):
            return False, f"字段 {field} 必须是0-100之间的数字"
    return True, None

# 评价指标权重（基于附录10的层次分析法等）
weights = {
    'teacher_quality': 0.25,  # 教师素质
    'teaching_attitude': 0.20,  # 教学态度
    'teaching_content': 0.20,  # 教学内容
    'teaching_method': 0.15,  # 教学方法
    'teaching_effect': 0.20   # 教学效果
}

# 马尔科夫链转移矩阵（简化示例）
transition_matrix = np.array([
    [0.7, 0.2, 0.1],
    [0.3, 0.5, 0.2],
    [0.1, 0.3, 0.6]
])

@app.route('/courses', methods=['GET', 'POST'])
def courses():
    if 'user_id' not in session:
        return jsonify({'error': '未登录'}), 401
    
    db = load_data()
    
    if request.method == 'GET':
        # 教师可以看到所有课程，学生只能看到已选课程
        if session['role'] == 'teacher':
            return jsonify(db.get('courses', []))
        else:
            # 获取学生已选课程
            enrollments = db.get('course_enrollments', [])
            student_enrollments = [e for e in enrollments if e['student_id'] == session['user_id']]
            enrolled_course_ids = [e['course_id'] for e in student_enrollments]
            enrolled_courses = [c for c in db.get('courses', []) if c['id'] in enrolled_course_ids]
            return jsonify(enrolled_courses)
    
    if session['role'] != 'teacher':
        return jsonify({'error': '权限不足'}), 403
    
    data = request.json
    course = {
        'id': len(db.get('courses', [])) + 1,
        'name': data['name'],
        'description': data['description'],
        'teacher_id': session['user_id'],
        'teacher_name': session['name'],
        'created_at': datetime.now().isoformat(),
        'schedule': data.get('schedule', '')
    }
    
    if 'courses' not in db:
        db['courses'] = []
    db['courses'].append(course)
    save_data(db)
    return jsonify(course)

@app.route('/courses/<int:course_id>/enroll', methods=['POST'])
def enroll_course(course_id):
    if 'user_id' not in session or session['role'] != 'student':
        return jsonify({'error': '权限不足'}), 403
    
    db = load_data()
    
    # 检查课程是否存在
    course = next((c for c in db.get('courses', []) if c['id'] == course_id), None)
    if not course:
        return jsonify({'error': '课程不存在'}), 404
    
    # 检查是否已经选课
    enrollments = db.get('course_enrollments', [])
    existing = next((e for e in enrollments if e['course_id'] == course_id and e['student_id'] == session['user_id']), None)
    if existing:
        return jsonify({'error': '已经选修此课程'}), 400
    
    # 添加选课记录
    enrollment = {
        'id': len(enrollments) + 1,
        'course_id': course_id,
        'student_id': session['user_id'],
        'student_name': session['name'],
        'enrolled_at': datetime.now().isoformat()
    }
    
    if 'course_enrollments' not in db:
        db['course_enrollments'] = []
    db['course_enrollments'].append(enrollment)
    save_data(db)
    return jsonify({'success': True, 'message': '选课成功'})

@app.route('/courses/<int:course_id>/drop', methods=['POST'])
def drop_course(course_id):
    if 'user_id' not in session or session['role'] != 'student':
        return jsonify({'error': '权限不足'}), 403
    
    db = load_data()
    
    # 查找并删除选课记录
    enrollments = db.get('course_enrollments', [])
    enrollment_index = None
    for i, e in enumerate(enrollments):
        if e['course_id'] == course_id and e['student_id'] == session['user_id']:
            enrollment_index = i
            break
    
    if enrollment_index is None:
        return jsonify({'error': '未选修此课程'}), 400
    
    enrollments.pop(enrollment_index)
    save_data(db)
    return jsonify({'success': True, 'message': '退课成功'})

@app.route('/available_courses', methods=['GET'])
def available_courses():
    if 'user_id' not in session or session['role'] != 'student':
        return jsonify({'error': '权限不足'}), 403
    
    db = load_data()
    
    # 获取学生已选课程ID
    enrollments = db.get('course_enrollments', [])
    enrolled_course_ids = [e['course_id'] for e in enrollments if e['student_id'] == session['user_id']]
    
    # 返回未选课程
    all_courses = db.get('courses', [])
    available_courses = [c for c in all_courses if c['id'] not in enrolled_course_ids]
    
    return jsonify(available_courses)

@app.route('/assignments', methods=['GET', 'POST'])
def assignments():
    if 'user_id' not in session:
        return jsonify({'error': '未登录'}), 401
    
    db = load_data()
    
    if request.method == 'GET':
        # 根据用户角色返回不同的作业列表
        if session['role'] == 'teacher':
            # 教师可以看到自己创建的所有作业
            teacher_assignments = [a for a in db['assignments'] if a['teacher_id'] == session['user_id']]
            return jsonify(teacher_assignments)
        else:
            # 学生只能看到已选课程的作业
            enrollments = db.get('course_enrollments', [])
            student_enrollments = [e for e in enrollments if e['student_id'] == session['user_id']]
            enrolled_course_ids = [e['course_id'] for e in student_enrollments]
            student_assignments = [a for a in db['assignments'] if a['course_id'] in enrolled_course_ids]
            return jsonify(student_assignments)
    
    if session['role'] != 'teacher':
        return jsonify({'error': '权限不足'}), 403
    
    data = request.json
    
    # 检查课程ID是否存在且属于当前教师
    course_id = data.get('course_id')
    if not course_id:
        return jsonify({'error': '必须指定课程ID'}), 400
    
    course = next((c for c in db.get('courses', []) if c['id'] == course_id and c['teacher_id'] == session['user_id']), None)
    if not course:
        return jsonify({'error': '课程不存在或无权限'}), 404
    
    assignment = {
        'id': len(db['assignments']) + 1,
        'course_id': course_id,
        'course_name': course['name'],
        'title': data['title'],
        'content': data['content'],
        'teacher_id': session['user_id'],
        'teacher_name': session['name'],
        'created_at': datetime.now().isoformat(),
        'due_date': data.get('due_date')
    }
    db['assignments'].append(assignment)
    save_data(db)
    return jsonify(assignment)

@app.route('/assignment_submissions', methods=['GET', 'POST'])
def assignment_submissions():
    if 'user_id' not in session:
        return jsonify({'error': '未登录'}), 401
    
    db = load_data()
    
    if request.method == 'GET':
        if session['role'] == 'teacher':
            # 教师可以看到所有提交
            return jsonify(db.get('assignment_submissions', []))
        else:
            # 学生只能看到自己的提交
            submissions = [s for s in db.get('assignment_submissions', []) if s['student_id'] == session['user_id']]
            return jsonify(submissions)
    
    if session['role'] != 'student':
        return jsonify({'error': '只有学生可以提交作业'}), 403
    
    data = request.json
    submission = {
        'id': len(db.get('assignment_submissions', [])) + 1,
        'assignment_id': data['assignment_id'],
        'student_id': session['user_id'],
        'student_name': session['name'],
        'content': data['content'],
        'submitted_at': datetime.now().isoformat(),
        'status': 'submitted',  # submitted, graded
        'grade': None,
        'comment': None
    }
    
    if 'assignment_submissions' not in db:
        db['assignment_submissions'] = []
    
    db['assignment_submissions'].append(submission)
    save_data(db)
    return jsonify(submission)

@app.route('/exam_questions', methods=['GET', 'POST'])
def exam_questions():
    if 'user_id' not in session:
        return jsonify({'error': '未登录'}), 401
    
    db = load_data()
    
    if request.method == 'GET':
        exam_id = request.args.get('exam_id')
        if exam_id:
            questions = [q for q in db.get('exam_questions', []) if q['exam_id'] == int(exam_id)]
            return jsonify(questions)
        return jsonify(db.get('exam_questions', []))
    
    if session['role'] != 'teacher':
        return jsonify({'error': '权限不足'}), 403
    
    data = request.json
    question = {
        'id': len(db.get('exam_questions', [])) + 1,
        'exam_id': data['exam_id'],
        'question': data['question'],
        'options': data.get('options', []),  # 选择题选项
        'correct_answer': data['correct_answer'],
        'question_type': data.get('question_type', 'single_choice'),  # single_choice, multiple_choice, text
        'points': data.get('points', 1),
        'created_by': session['user_id']
    }
    
    if 'exam_questions' not in db:
        db['exam_questions'] = []
    
    db['exam_questions'].append(question)
    save_data(db)
    return jsonify(question)

@app.route('/exam_answers', methods=['GET', 'POST'])
def exam_answers():
    if 'user_id' not in session:
        return jsonify({'error': '未登录'}), 401
    
    db = load_data()
    
    if request.method == 'GET':
        exam_id = request.args.get('exam_id')
        if session['role'] == 'teacher':
            # 教师可以看到所有答案
            answers = [a for a in db.get('exam_answers', []) if a['exam_id'] == int(exam_id)] if exam_id else db.get('exam_answers', [])
        else:
            # 学生只能看到自己的答案
            answers = [a for a in db.get('exam_answers', []) if a['student_id'] == session['user_id']]
            if exam_id:
                answers = [a for a in answers if a['exam_id'] == int(exam_id)]
        return jsonify(answers)
    
    if session['role'] != 'student':
        return jsonify({'error': '只有学生可以提交答案'}), 403
    
    data = request.json
    answer = {
        'id': len(db.get('exam_answers', [])) + 1,
        'exam_id': data['exam_id'],
        'question_id': data['question_id'],
        'student_id': session['user_id'],
        'student_name': session['name'],
        'answer': data['answer'],
        'submitted_at': datetime.now().isoformat(),
        'is_correct': None,  # 自动评分后设置
        'points_earned': 0
    }
    
    # 自动评分
    question = next((q for q in db.get('exam_questions', []) if q['id'] == data['question_id']), None)
    if question:
        if question['question_type'] in ['single_choice', 'multiple_choice']:
            answer['is_correct'] = answer['answer'] == question['correct_answer']
            answer['points_earned'] = question['points'] if answer['is_correct'] else 0
        # 文本题需要教师手动评分
    
    if 'exam_answers' not in db:
        db['exam_answers'] = []
    
    db['exam_answers'].append(answer)
    save_data(db)
    return jsonify(answer)

@app.route('/statistics', methods=['GET'])
def statistics():
    if 'user_id' not in session:
        return jsonify({'error': '未登录'}), 401
    
    db = load_data()
    
    if session['role'] != 'teacher':
        return jsonify({'error': '权限不足'}), 403
    
    # 计算各种统计数据
    stats = {
        'total_students': len([u for u in db['users'] if u['role'] == 'student']),
        'total_assignments': len(db['assignments']),
        'total_submissions': len(db.get('assignment_submissions', [])),
        'total_exams': len(db['exams']),
        'total_grades': len(db['grades']),
        'average_evaluation_score': 0,
        'assignment_completion_rate': 0,
        'exam_participation_rate': 0
    }
    
    # 计算平均评价分数
    evaluations = db.get('evaluations', [])
    if evaluations:
        total_score = 0
        for eval_data in evaluations:
            scores = eval_data.get('scores', {})
            score_sum = sum(scores.values())
            total_score += score_sum / len(scores) if scores else 0
        stats['average_evaluation_score'] = round(total_score / len(evaluations), 2) if evaluations else 0

    # 新：按课程统计所有学生的课程评价，供教师在统计页查看
    by_course = {}
    for e in evaluations:
        cid = e.get('course_id')
        by_course.setdefault(cid, {'course_name': e.get('course_name',''), 'scores': []})
        # 用总分作为简化的汇总指标
        s = e.get('scores') or {}
        vals = [v for v in s.values() if isinstance(v, (int, float))]
        total = sum(vals)/len(vals) if vals else 0
        by_course[cid]['scores'].append(total)
    stats['evaluations_by_course'] = [{'course_id': k, 'course_name': v['course_name'], 'avg_score': (sum(v['scores'])/len(v['scores']) if v['scores'] else 0), 'count': len(v['scores'])} for k,v in by_course.items()]
    
    # 计算作业完成率
    if stats['total_assignments'] > 0 and stats['total_students'] > 0:
        expected_submissions = stats['total_assignments'] * stats['total_students']
        stats['assignment_completion_rate'] = round((stats['total_submissions'] / expected_submissions) * 100, 2)
    
    # 计算考试参与率
    if stats['total_exams'] > 0 and stats['total_students'] > 0:
        expected_participants = stats['total_exams'] * stats['total_students']
        exam_answers = db.get('exam_answers', [])
        unique_participants = len(set((a['exam_id'], a['student_id']) for a in exam_answers))
        stats['exam_participation_rate'] = round((unique_participants / expected_participants) * 100, 2)
    
    return jsonify(stats)

@app.route('/student_progress/<int:student_id>', methods=['GET'])
def student_progress(student_id):
    if 'user_id' not in session:
        return jsonify({'error': '未登录'}), 401
    
    # 教师可以查看任何学生，学生只能查看自己
    if session['role'] != 'teacher' and session['user_id'] != student_id:
        return jsonify({'error': '权限不足'}), 403
    
    db = load_data()
    
    progress = {
        'assignments_submitted': len([s for s in db.get('assignment_submissions', []) if s['student_id'] == student_id]),
        'assignments_graded': len([s for s in db.get('assignment_submissions', []) if s['student_id'] == student_id and s['status'] == 'graded']),
        'exams_taken': len(set(a['exam_id'] for a in db.get('exam_answers', []) if a['student_id'] == student_id)),
        'average_grade': 0,
        'evaluations_given': len([e for e in db.get('evaluations', []) if e['student_id'] == student_id])
    }
    
    # 计算平均成绩
    student_grades = [g['score'] for g in db['grades'] if g['student_id'] == student_id]
    if student_grades:
        progress['average_grade'] = round(sum(student_grades) / len(student_grades), 2)
    
    return jsonify(progress)

@app.route('/discussions', methods=['GET', 'POST'])
def discussions():
    if 'user_id' not in session:
        return jsonify({'error': '未登录'}), 401
    
    db = load_data()
    
    if request.method == 'GET':
        return jsonify(db.get('discussions', []))
    
    data = request.json
    discussion = {
        'id': len(db.get('discussions', [])) + 1,
        'title': data['title'],
        'content': data['content'],
        'author_id': session['user_id'],
        'author_name': session['name'],
        'author_role': session['role'],
        'created_at': datetime.now().isoformat(),
        'replies': []
    }
    
    if 'discussions' not in db:
        db['discussions'] = []
    
    db['discussions'].append(discussion)
    save_data(db)
    return jsonify(discussion)

@app.route('/discussions/<int:discussion_id>/replies', methods=['GET', 'POST'])
def discussion_replies(discussion_id):
    if 'user_id' not in session:
        return jsonify({'error': '未登录'}), 401
    
    db = load_data()
    discussion = next((d for d in db.get('discussions', []) if d['id'] == discussion_id), None)
    
    if not discussion:
        return jsonify({'error': '讨论不存在'}), 404
    
    if request.method == 'GET':
        return jsonify(discussion['replies'])
    
    data = request.json
    reply = {
        'id': len(discussion['replies']) + 1,
        'content': data['content'],
        'author_id': session['user_id'],
        'author_name': session['name'],
        'author_role': session['role'],
        'created_at': datetime.now().isoformat()
    }
    
    discussion['replies'].append(reply)
    save_data(db)
    return jsonify(reply)

@app.route('/assignment_submissions/<int:submission_id>/grade', methods=['PUT'])
def grade_submission(submission_id):
    if 'user_id' not in session or session['role'] != 'teacher':
        return jsonify({'error': '权限不足'}), 403
    
    db = load_data()
    submission = next((s for s in db.get('assignment_submissions', []) if s['id'] == submission_id), None)
    
    if not submission:
        return jsonify({'error': '提交记录不存在'}), 404
    
    data = request.json
    submission['grade'] = data.get('grade')
    submission['comment'] = data.get('comment')
    submission['status'] = 'graded'
    submission['graded_at'] = datetime.now().isoformat()
    submission['graded_by'] = session['name']
    
    save_data(db)
    return jsonify(submission)

@app.route('/notices', methods=['GET', 'POST'])
def notices():
    if 'user_id' not in session:
        return jsonify({'error': '未登录'}), 401
    
    db = load_data()
    
    if request.method == 'GET':
        return jsonify(db['notices'])
    
    if session['role'] != 'teacher':
        return jsonify({'error': '权限不足'}), 403
    
    data = request.json
    notice = {
        'id': len(db['notices']) + 1,
        'title': data['title'],
        'content': data['content'],
        'teacher_id': session['user_id'],
        'teacher_name': session['name'],
        'created_at': datetime.now().isoformat()
    }
    db['notices'].append(notice)
    save_data(db)
    return jsonify(notice)

@app.route('/exams', methods=['GET', 'POST'])
def exams():
    if 'user_id' not in session:
        return jsonify({'error': '未登录'}), 401
    
    db = load_data()
    
    if request.method == 'GET':
        # 根据用户角色返回不同的考试列表
        if session['role'] == 'teacher':
            # 教师可以看到自己创建的所有考试
            teacher_exams = [e for e in db['exams'] if e['teacher_id'] == session['user_id']]
            return jsonify(teacher_exams)
        else:
            # 学生只能看到已选课程的考试
            enrollments = db.get('course_enrollments', [])
            student_enrollments = [e for e in enrollments if e['student_id'] == session['user_id']]
            enrolled_course_ids = [e['course_id'] for e in student_enrollments]
            student_exams = [e for e in db['exams'] if e['course_id'] in enrolled_course_ids]
            return jsonify(student_exams)
    
    if session['role'] != 'teacher':
        return jsonify({'error': '权限不足'}), 403
    
    data = request.json
    
    # 检查课程ID是否存在且属于当前教师
    course_id = data.get('course_id')
    if not course_id:
        return jsonify({'error': '必须指定课程ID'}), 400
    
    course = next((c for c in db.get('courses', []) if c['id'] == course_id and c['teacher_id'] == session['user_id']), None)
    if not course:
        return jsonify({'error': '课程不存在或无权限'}), 404
    
    exam = {
        'id': len(db['exams']) + 1,
        'course_id': course_id,
        'course_name': course['name'],
        'title': data['title'],
        'content': data['content'],
        'teacher_id': session['user_id'],
        'teacher_name': session['name'],
        'created_at': datetime.now().isoformat(),
        'exam_date': data.get('exam_date')
    }
    db['exams'].append(exam)
    save_data(db)
    return jsonify(exam)

@app.route('/exams/<int:exam_id>/questions', methods=['GET'])
def get_exam_questions(exam_id):
    if 'user_id' not in session:
        return jsonify({'error': '未登录'}), 401
    
    db = load_data()
    
    # 检查考试是否存在
    exam = next((e for e in db['exams'] if e['id'] == exam_id), None)
    if not exam:
        return jsonify({'error': '考试不存在'}), 404
    
    # 获取考试问题
    questions = [q for q in db.get('exam_questions', []) if q['exam_id'] == exam_id]
    
    return jsonify({
        'title': exam['title'],
        'questions': questions
    })

@app.route('/exams/<int:exam_id>/submit', methods=['POST'])
def submit_exam(exam_id):
    if 'user_id' not in session or session['role'] != 'student':
        return jsonify({'error': '权限不足'}), 403
    
    data = request.json
    answers = data.get('answers', {})
    
    db = load_data()
    
    # 检查考试是否存在
    exam = next((e for e in db['exams'] if e['id'] == exam_id), None)
    if not exam:
        return jsonify({'error': '考试不存在'}), 404
    
    # 保存答案
    if 'exam_answers' not in db:
        db['exam_answers'] = []
    
    for question_id, answer in answers.items():
        exam_answer = {
            'id': len(db['exam_answers']) + 1,
            'exam_id': exam_id,
            'question_id': int(question_id),
            'student_id': session['user_id'],
            'student_name': session['name'],
            'answer': answer,
            'submitted_at': datetime.now().isoformat()
        }
        db['exam_answers'].append(exam_answer)
    
    save_data(db)
    return jsonify({'success': True, 'message': '考试提交成功'})

@app.route('/grades', methods=['GET', 'POST'])
def grades():
    if 'user_id' not in session:
        return jsonify({'error': '未登录'}), 401
    
    db = load_data()
    
    if request.method == 'GET':
        if session['role'] == 'teacher':
            return jsonify(db['grades'])
        else:
            # 学生只能看到自己的成绩
            student_grades = [g for g in db['grades'] if g['student_id'] == session['user_id']]
            return jsonify(student_grades)
    
    if session['role'] != 'teacher':
        return jsonify({'error': '权限不足'}), 403
    
    data = request.json
    grade = {
        'id': len(db['grades']) + 1,
        'student_id': data['student_id'],
        'student_name': data['student_name'],
        'exam_id': data['exam_id'],
        'exam_title': data['exam_title'],
        'score': data['score'],
        'teacher_id': session['user_id'],
        'created_at': datetime.now().isoformat()
    }
    db['grades'].append(grade)
    save_data(db)
    return jsonify(grade)

@app.route('/evaluations', methods=['GET', 'POST'])
def evaluations():
    if 'user_id' not in session:
        return jsonify({'error': '未登录'}), 401
    
    db = load_data()
    
    if request.method == 'GET':
        if session['role'] == 'teacher':
            # 教师可以看到所有评价
            return jsonify(db.get('evaluations', []))
        else:
            # 学生只能看到自己的评价
            student_evaluations = []
            for e in db.get('evaluations', []):
                if e['student_id'] == session['user_id']:
                    # 如果是匿名评价，不显示学生姓名
                    if e.get('is_anonymous', False):
                        e = e.copy()
                        e['student_name'] = '匿名'
                    student_evaluations.append(e)
            return jsonify(student_evaluations)
    
    if session['role'] != 'student':
        return jsonify({'error': '只有学生可以提交评价'}), 403
    
    data = request.json
    
    # 验证输入数据
    scores = data.get('scores')
    if not scores:
        return jsonify({'error': '必须提供评价分数'}), 400
    
    is_valid, error_msg = validate_evaluation_scores(scores)
    if not is_valid:
        return jsonify({'error': error_msg}), 400
    
    # 检查课程ID是否存在且学生已选修
    course_id = data.get('course_id')
    if not course_id:
        return jsonify({'error': '必须指定课程ID'}), 400
    
    # 验证学生是否选修了此课程
    enrollments = db.get('course_enrollments', [])
    enrollment = next((e for e in enrollments if e['course_id'] == course_id and e['student_id'] == session['user_id']), None)
    if not enrollment:
        return jsonify({'error': '未选修此课程，无法评价'}), 403
    
    course = next((c for c in db.get('courses', []) if c['id'] == course_id), None)
    if not course:
        return jsonify({'error': '课程不存在'}), 404
    
    evaluation = {
        'id': len(db.get('evaluations', [])) + 1,
        'student_id': session['user_id'],
        'student_name': session['name'],
        'course_id': course_id,
        'course_name': course['name'],
        'scores': data['scores'],
        'comments': data.get('comments', ''),
        'is_anonymous': data.get('is_anonymous', True),  # 默认匿名
        'created_at': datetime.now().isoformat(),
        # 扩展字段：task_id, duration, validity
        'task_id': data.get('task_id'),
        'duration': data.get('duration'),
        'is_valid': True,
        'invalid_reason': None
    }
    
    if 'evaluations' not in db:
        db['evaluations'] = []
    # 无效问卷检测：
    # 1) 作答时长过短（小于3分钟）视为无效
    try:
        dur = float(evaluation.get('duration')) if evaluation.get('duration') is not None else None
    except Exception:
        dur = None
    if dur is not None and dur < 180:
        evaluation['is_valid'] = False
        evaluation['invalid_reason'] = 'duration_too_short'
    else:
        # 2) 全部评分项相同视为无效答卷（只有在时长满足时才进行此检查）
        scores_vals = [v for v in evaluation['scores'].values() if isinstance(v, (int, float))]
        if scores_vals and all(v == scores_vals[0] for v in scores_vals):
            evaluation['is_valid'] = False
            evaluation['invalid_reason'] = 'uniform_answers'

    db['evaluations'].append(evaluation)
    save_data(db)
    return jsonify(evaluation)

@app.route('/feedback', methods=['POST'])
def feedback():
    if 'user_id' not in session or session['role'] != 'student':
        return jsonify({'error': '权限不足'}), 403
    
    data = request.json
    db = load_data()
    
    fb = {
        'id': len(db['feedback']) + 1,
        'student_id': session['user_id'],  # 匿名但记录ID用于管理
        'content': data['content'],
        'is_anonymous': True,
        'created_at': datetime.now().isoformat()
    }
    db['feedback'].append(fb)
    save_data(db)
    return jsonify({'success': True, 'message': '意见提交成功'})

@app.route('/my_submissions', methods=['GET'])
def my_submissions():
    if 'user_id' not in session or session['role'] != 'student':
        return jsonify({'error': '权限不足'}), 403
    
    db = load_data()
    submissions = db.get('assignment_submissions', [])
    
    # 过滤当前学生的提交
    my_subs = [s for s in submissions if s['student_id'] == session['user_id']]
    
    # 添加作业标题信息
    for sub in my_subs:
        assignment = next((a for a in db['assignments'] if a['id'] == sub['assignment_id']), None)
        if assignment:
            sub['assignment_title'] = assignment['title']
    
    return jsonify(my_subs)

@app.route('/evaluate', methods=['POST'])
def evaluate():
    data = request.json
    scores = data.get('scores', {})
    
    # 计算加权平均
    total_score = 0
    for key, weight in weights.items():
        score = scores.get(key, 0)
        total_score += score * weight
    
    # 应用马尔科夫链（简化：根据当前分数预测下一状态）
    state = int(total_score // 33.33)  # 0,1,2 对应低中高
    state = min(state, 2)
    next_state_probs = transition_matrix[state]
    predicted_next = np.argmax(next_state_probs)
    
    result = {
        'total_score': round(total_score, 2),
        'grade': '优秀' if total_score >= 85 else '良好' if total_score >= 70 else '合格' if total_score >= 60 else '不合格',
        'predicted_next_state': '高' if predicted_next == 2 else '中' if predicted_next == 1 else '低'
    }
    
    return jsonify(result)

# 课件管理
UPLOAD_FOLDER = app.config['UPLOAD_FOLDER']
ALLOWED_EXTENSIONS = {'pdf', 'doc', 'docx', 'ppt', 'pptx', 'xls', 'xlsx', 'txt', 'zip', 'rar'}

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

def allowed_file(filename):
    return validate_file_extension(filename)

@app.route('/course_materials', methods=['GET', 'POST'])
def course_materials():
    if 'user_id' not in session:
        return jsonify({'error': '未登录'}), 401
    
    db = load_data()
    
    if request.method == 'GET':
        course_id = request.args.get('course_id')
        if course_id:
            # 获取指定课程的课件
            materials = [m for m in db.get('course_materials', []) if m['course_id'] == int(course_id)]
            
            # 权限检查：教师可以查看自己课程的课件，学生只能查看已选课程的课件
            if session['role'] == 'teacher':
                course = next((c for c in db.get('courses', []) if c['id'] == int(course_id) and c['teacher_id'] == session['user_id']), None)
                if not course:
                    return jsonify({'error': '无权限查看此课程课件'}), 403
            else:
                enrollments = db.get('course_enrollments', [])
                enrollment = next((e for e in enrollments if e['course_id'] == int(course_id) and e['student_id'] == session['user_id']), None)
                if not enrollment:
                    return jsonify({'error': '未选修此课程'}), 403
            
            return jsonify(materials)
        else:
            # 获取用户相关的所有课件
            if session['role'] == 'teacher':
                # 教师可以看到自己所有课程的课件
                teacher_courses = [c['id'] for c in db.get('courses', []) if c['teacher_id'] == session['user_id']]
                materials = [m for m in db.get('course_materials', []) if m['course_id'] in teacher_courses]
            else:
                # 学生可以看到已选课程的课件
                enrollments = db.get('course_enrollments', [])
                student_courses = [e['course_id'] for e in enrollments if e['student_id'] == session['user_id']]
                materials = [m for m in db.get('course_materials', []) if m['course_id'] in student_courses]
            return jsonify(materials)
    
    if session['role'] != 'teacher':
        return jsonify({'error': '只有教师可以上传课件'}), 403
    
    # 处理文件上传
    if 'file' not in request.files:
        return jsonify({'error': '没有文件'}), 400
    
    file = request.files['file']
    course_id = request.form.get('course_id')
    title = request.form.get('title', file.filename)
    description = request.form.get('description', '')
    
    if not course_id:
        return jsonify({'error': '必须指定课程ID'}), 400
    
    # 检查课程权限
    course = next((c for c in db.get('courses', []) if c['id'] == int(course_id) and c['teacher_id'] == session['user_id']), None)
    if not course:
        return jsonify({'error': '课程不存在或无权限'}), 404
    
    if file.filename == '':
        return jsonify({'error': '没有选择文件'}), 400
    
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        # 添加时间戳避免文件名冲突
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_')
        filename = timestamp + filename
        file_path = os.path.join(UPLOAD_FOLDER, filename)
        file.save(file_path)
        
        material = {
            'id': len(db.get('course_materials', [])) + 1,
            'course_id': int(course_id),
            'course_name': course['name'],
            'title': title,
            'description': description,
            'filename': filename,
            'original_filename': file.filename,
            'file_path': file_path,
            'file_size': os.path.getsize(file_path),
            'uploaded_by': session['user_id'],
            'uploaded_by_name': session['name'],
            'uploaded_at': datetime.now().isoformat()
        }
        
        if 'course_materials' not in db:
            db['course_materials'] = []
        
        db['course_materials'].append(material)
        save_data(db)
        return jsonify(material)
    
    return jsonify({'error': '文件类型不允许'}), 400

@app.route('/course_materials/<int:material_id>/download', methods=['GET'])
def download_material(material_id):
    if 'user_id' not in session:
        return jsonify({'error': '未登录'}), 401
    
    db = load_data()
    material = next((m for m in db.get('course_materials', []) if m['id'] == material_id), None)
    
    if not material:
        return jsonify({'error': '课件不存在'}), 404
    
    # 权限检查
    if session['role'] == 'teacher':
        course = next((c for c in db.get('courses', []) if c['id'] == material['course_id'] and c['teacher_id'] == session['user_id']), None)
        if not course:
            return jsonify({'error': '无权限下载此课件'}), 403
    else:
        enrollments = db.get('course_enrollments', [])
        enrollment = next((e for e in enrollments if e['course_id'] == material['course_id'] and e['student_id'] == session['user_id']), None)
        if not enrollment:
            return jsonify({'error': '未选修此课程'}), 403
    
    try:
        return send_from_directory(UPLOAD_FOLDER, material['filename'], as_attachment=True, download_name=material['original_filename'])
    except FileNotFoundError:
        return jsonify({'error': '文件不存在'}), 404

@app.route('/course_materials/<int:material_id>', methods=['DELETE'])
def delete_material(material_id):
    if 'user_id' not in session or session['role'] != 'teacher':
        return jsonify({'error': '权限不足'}), 403
    
    db = load_data()
    material = next((m for m in db.get('course_materials', []) if m['id'] == material_id), None)
    
    if not material:
        return jsonify({'error': '课件不存在'}), 404
    
    # 检查权限
    course = next((c for c in db.get('courses', []) if c['id'] == material['course_id'] and c['teacher_id'] == session['user_id']), None)
    if not course:
        return jsonify({'error': '无权限删除此课件'}), 403
    
    # 删除文件
    try:
        if os.path.exists(material['file_path']):
            os.remove(material['file_path'])
    except OSError:
        pass  # 文件可能已经被删除
    
    # 从数据库中删除记录
    materials = db.get('course_materials', [])
    materials[:] = [m for m in materials if m['id'] != material_id]
    save_data(db)
    
    return jsonify({'success': True, 'message': '课件已删除'})

@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

@app.route('/student')
def student_page():
    return send_from_directory('.', 'student.html')

@app.route('/teacher.html')
def teacher_page():
    return send_from_directory('.', 'teacher.html')

@app.route('/student.html')
def student_page_html():
    return send_from_directory('.', 'student.html')

@app.route('/test.html')
def test_page_html():
    return send_from_directory('.', 'test.html')


@app.route('/admin_rbac')
def admin_rbac():
    return send_from_directory('.', 'admin_rbac.html')


@app.route('/admin_templates')
def admin_templates():
    return send_from_directory('.', 'admin_templates.html')


@app.route('/reports')
def reports_page():
    return send_from_directory('.', 'reports.html')

if __name__ == '__main__':
    app.run(debug=True, host='localhost', port=8000)