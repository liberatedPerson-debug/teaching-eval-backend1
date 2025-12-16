from flask import Blueprint, request, jsonify, session
import json
import os
from datetime import datetime

evaluation_admin_bp = Blueprint('evaluation_admin', __name__)

DATA_FILE = 'data.json'


def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}


def save_data(data):
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def require_role(roles):
    def _decorator(func):
        def wrapper(*args, **kwargs):
            if 'user_id' not in session:
                return jsonify({'error': '未登录'}), 401
            if session.get('role') not in roles:
                return jsonify({'error': '权限不足'}), 403
            return func(*args, **kwargs)
        wrapper.__name__ = func.__name__
        return wrapper
    return _decorator


@evaluation_admin_bp.route('/indicators', methods=['GET', 'POST'])
@require_role(['teacher', 'admin'])
def indicators():
    db = load_data()
    if request.method == 'GET':
        return jsonify(db.get('indicators', []))

    data = request.json
    indicator = {
        'id': len(db.get('indicators', [])) + 1,
        'name': data['name'],
        'description': data.get('description', ''),
        'weight': float(data.get('weight', 0))
    }
    if 'indicators' not in db:
        db['indicators'] = []
    db['indicators'].append(indicator)
    save_data(db)
    return jsonify(indicator)


@evaluation_admin_bp.route('/indicators/<int:indicator_id>', methods=['PUT', 'DELETE'])
@require_role(['teacher', 'admin'])
def indicator_detail(indicator_id):
    db = load_data()
    inds = db.get('indicators', [])
    idx = next((i for i, it in enumerate(inds) if it['id'] == indicator_id), None)
    if idx is None:
        return jsonify({'error': '指标不存在'}), 404
    if request.method == 'DELETE':
        removed = inds.pop(idx)
        save_data(db)
        return jsonify({'message': '已删除', 'indicator': removed})
    data = request.json
    inds[idx].update({k: data[k] for k in data if k in ['name', 'description', 'weight']})
    save_data(db)
    return jsonify(inds[idx])


@evaluation_admin_bp.route('/templates', methods=['GET', 'POST'])
@require_role(['teacher', 'admin'])
def templates():
    db = load_data()
    if request.method == 'GET':
        return jsonify(db.get('templates', []))
    data = request.json
    # create template with versions support
    template_id = len(db.get('templates', [])) + 1
    initial_version = {
        'version': 1,
        'questions': data.get('questions', []),
        'created_at': datetime.now().isoformat(),
        'notes': data.get('version_notes', '')
    }
    template = {
        'id': template_id,
        'name': data['name'],
        'description': data.get('description', ''),
        'versions': [initial_version],
        'current_version': 1,
        'created_at': datetime.now().isoformat()
    }
    if 'templates' not in db:
        db['templates'] = []
    db['templates'].append(template)
    save_data(db)
    return jsonify(template)


@evaluation_admin_bp.route('/templates/<int:template_id>', methods=['GET', 'PUT', 'DELETE'])
@require_role(['teacher', 'admin'])
def template_detail(template_id):
    db = load_data()
    tpls = db.get('templates', [])
    idx = next((i for i, t in enumerate(tpls) if t['id'] == template_id), None)
    if idx is None:
        return jsonify({'error': '模板不存在'}), 404
    if request.method == 'DELETE':
        removed = tpls.pop(idx)
        save_data(db)
        return jsonify({'message': '已删除', 'template': removed})
    if request.method == 'PUT':
        # Update template metadata or add a new version
        data = request.json
        if 'name' in data:
            tpls[idx]['name'] = data['name']
        if 'description' in data:
            tpls[idx]['description'] = data['description']
        # if questions provided, create a new version
        if 'questions' in data:
            versions = tpls[idx].setdefault('versions', [])
            last_version = versions[-1] if versions else {'version': 0}
            new_version_number = last_version.get('version', 0) + 1
            new_version = {
                'version': new_version_number,
                'questions': data['questions'],
                'created_at': datetime.now().isoformat(),
                'notes': data.get('version_notes', '')
            }
            versions.append(new_version)
            tpls[idx]['current_version'] = new_version_number
        save_data(db)
        return jsonify(tpls[idx])
    return jsonify(tpls[idx])


@evaluation_admin_bp.route('/templates/<int:template_id>/versions', methods=['GET'])
@require_role(['teacher', 'admin'])
def template_versions(template_id):
    db = load_data()
    tpls = db.get('templates', [])
    tpl = next((t for t in tpls if t['id'] == template_id), None)
    if not tpl:
        return jsonify({'error': '模板不存在'}), 404
    return jsonify(tpl.get('versions', []))


@evaluation_admin_bp.route('/reports/evaluations', methods=['GET'])
@require_role(['teacher', 'admin'])
def report_evaluations():
    db = load_data()
    evals = db.get('evaluations', [])
    # filters
    start = request.args.get('start_time')
    end = request.args.get('end_time')
    group_by = request.args.get('group_by', 'date')  # date or course

    def in_range(item):
        if not (start or end):
            return True
        try:
            t = datetime.fromisoformat(item.get('created_at', ''))
        except Exception:
            return False
        if start:
            try:
                s = datetime.fromisoformat(start)
                if t < s:
                    return False
            except Exception:
                pass
        if end:
            try:
                e = datetime.fromisoformat(end)
                if t > e:
                    return False
            except Exception:
                pass
        return True

    filtered = [e for e in evals if in_range(e)]

    # compute a total score per eval (average of score fields if dict)
    def score_of(e):
        s = e.get('scores') or {}
        if isinstance(s, dict):
            vals = [v for v in s.values() if isinstance(v, (int, float))]
            return sum(vals) / len(vals) if vals else 0
        return 0

    if group_by == 'course':
        by_course = {}
        for e in filtered:
            cid = e.get('course_id')
            by_course.setdefault(cid, {'course_name': e.get('course_name',''), 'scores': []})
            by_course[cid]['scores'].append(score_of(e))
        items = [{'course_id': k, 'course_name': v['course_name'], 'avg_score': (sum(v['scores'])/len(v['scores']) if v['scores'] else 0), 'count': len(v['scores'])} for k,v in by_course.items()]
        return jsonify({'items': items})
    else:
        # group by day
        by_day = {}
        for e in filtered:
            try:
                day = datetime.fromisoformat(e.get('created_at','')).date().isoformat()
            except Exception:
                day = 'unknown'
            by_day.setdefault(day, []).append(score_of(e))
        items = [{'day': k, 'avg_score': (sum(v)/len(v) if v else 0), 'count': len(v)} for k,v in sorted(by_day.items())]
        return jsonify({'items': items})


@evaluation_admin_bp.route('/reports/indicators', methods=['GET'])
@require_role(['teacher', 'admin'])
def report_indicators():
    db = load_data()
    evals = db.get('evaluations', [])
    # aggregate by indicator keys found in scores
    sums = {}
    counts = {}
    for e in evals:
        s = e.get('scores') or {}
        for k, v in s.items():
            if isinstance(v, (int, float)):
                sums[k] = sums.get(k, 0) + v
                counts[k] = counts.get(k, 0) + 1
    items = [{'indicator': k, 'avg': (sums[k]/counts[k]) if counts.get(k) else 0} for k in sums.keys()]
    return jsonify({'items': items})


@evaluation_admin_bp.route('/evaluation_tasks', methods=['GET', 'POST'])
@require_role(['teacher', 'admin'])
def evaluation_tasks():
    db = load_data()
    if request.method == 'GET':
        # 教师/管理员看到所有任务；学生应看到可答的 running 任务（并且任务属于学生已选课程）
        if session.get('role') in ['teacher', 'admin']:
            return jsonify(db.get('evaluation_tasks', []))
        else:
            # 学生视角：返回 status == 'running' 且目标包含学生所选课程的任务
            enrollments = db.get('course_enrollments', [])
            student_course_ids = [e['course_id'] for e in enrollments if e['student_id'] == session.get('user_id')]
            tasks = []
            for t in db.get('evaluation_tasks', []):
                if t.get('status') != 'running':
                    continue
                # scope course 的任务且有交集
                if t.get('scope') == 'course':
                    targets = t.get('target_ids', [])
                    if any(cid in targets for cid in student_course_ids):
                        tasks.append(t)
            return jsonify(tasks)
    data = request.json
    task = {
        'id': len(db.get('evaluation_tasks', [])) + 1,
        'title': data['title'],
        'scope': data.get('scope', 'course'),
        'target_ids': data.get('target_ids', []),
        'templates_by_subject': data.get('templates_by_subject', {}),
        'start_time': data.get('start_time'),
        'end_time': data.get('end_time'),
        'status': 'scheduled',
        'created_at': datetime.now().isoformat()
    }
    if 'evaluation_tasks' not in db:
        db['evaluation_tasks'] = []
    db['evaluation_tasks'].append(task)
    save_data(db)
    return jsonify(task)


@evaluation_admin_bp.route('/evaluation_tasks/<int:task_id>', methods=['PUT'])
@require_role(['teacher', 'admin'])
def evaluation_task_update(task_id):
    db = load_data()
    tasks = db.get('evaluation_tasks', [])
    idx = next((i for i, t in enumerate(tasks) if t['id'] == task_id), None)
    if idx is None:
        return jsonify({'error': '任务不存在'}), 404
    data = request.json
    if 'action' in data:
        if data['action'] == 'start':
            tasks[idx]['status'] = 'running'
        elif data['action'] == 'pause':
            tasks[idx]['status'] = 'paused'
        elif data['action'] == 'end':
            tasks[idx]['status'] = 'ended'
    else:
        tasks[idx].update({k: data[k] for k in data if k in ['title', 'start_time', 'end_time', 'templates_by_subject']})
    save_data(db)
    return jsonify(tasks[idx])


@evaluation_admin_bp.route('/evaluation_tasks/<int:task_id>/submissions', methods=['GET'])
@require_role(['teacher', 'admin'])
def evaluation_task_submissions(task_id):
    db = load_data()
    # 返回与 task_id 关联的 evaluations
    evals = [e for e in db.get('evaluations', []) if e.get('task_id') == task_id]
    # 也允许按课程过滤（query param course_id）
    course_id = request.args.get('course_id')
    if course_id:
        try:
            cid = int(course_id)
            evals = [e for e in evals if e.get('course_id') == cid]
        except Exception:
            pass
    return jsonify({'task_id': task_id, 'submissions': evals})
