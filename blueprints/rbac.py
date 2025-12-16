from flask import Blueprint, request, jsonify, session
import json
import os
from datetime import datetime

rbac_bp = Blueprint('rbac', __name__)

DATA_FILE = 'data.json'

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

def save_data(data):
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def require_permission(permission):
    def decorator(f):
        def wrapper(*args, **kwargs):
            if 'user_id' not in session:
                return jsonify({'error': '未登录'}), 401
            db = load_data()
            user = next((u for u in db.get('users',[]) if u['id'] == session['user_id']), None)
            if not user:
                return jsonify({'error':'用户不存在'}), 404
            # gather permissions from user's roles
            perms = set()
            for rid in user.get('roles', []):
                role = next((r for r in db.get('roles',[]) if r['id']==rid), None)
                if role:
                    perms.update(role.get('permissions', []))
            if permission not in perms:
                return jsonify({'error': '权限不足'}), 403
            # record audit log
            logs = db.get('audit_logs', [])
            logs.append({'user_id': user['id'], 'username': user.get('username', user.get('name','unknown')), 'permission': permission, 'path': request.path, 'method': request.method, 'time': datetime.now().isoformat()})
            db['audit_logs'] = logs
            save_data(db)
            return f(*args, **kwargs)
        wrapper.__name__ = f.__name__
        return wrapper
    return decorator


@rbac_bp.route('/roles', methods=['GET', 'POST'])
def roles():
    db = load_data()
    if request.method == 'GET':
        return jsonify(db.get('roles', []))
    data = request.json
    role = {'id': len(db.get('roles', [])) + 1, 'name': data['name'], 'description': data.get('description',''), 'permissions': data.get('permissions', [])}
    db.setdefault('roles', []).append(role)
    # append audit log for creation
    logs = db.get('audit_logs', [])
    uname = None
    try:
        actor = next((u for u in db.get('users',[]) if u['id']==session.get('user_id')), None)
        uname = actor.get('username') if actor else session.get('name')
    except Exception:
        uname = session.get('name')
    logs.append({'user_id': session.get('user_id'), 'username': uname or 'unknown', 'permission': 'roles.create', 'path': request.path, 'method': request.method, 'time': datetime.now().isoformat()})
    db['audit_logs'] = logs
    save_data(db)
    return jsonify(role)


@rbac_bp.route('/roles/<int:role_id>', methods=['PUT', 'DELETE'])
def role_detail(role_id):
    db = load_data()
    roles = db.get('roles', [])
    idx = next((i for i,r in enumerate(roles) if r['id']==role_id), None)
    if idx is None:
        return jsonify({'error':'角色不存在'}), 404
    if request.method == 'DELETE':
        removed = roles.pop(idx)
        # append audit log
        logs = db.get('audit_logs', [])
        uname = None
        try:
            user = next((u for u in db.get('users',[]) if u['id']==session.get('user_id')), None)
            uname = user.get('username') if user else session.get('name')
        except Exception:
            uname = session.get('name')
        logs.append({'user_id': session.get('user_id'), 'username': uname or 'unknown', 'permission': 'roles.delete', 'path': request.path, 'method': request.method, 'time': datetime.now().isoformat()})
        db['audit_logs'] = logs
        save_data(db)
        return jsonify({'message':'已删除','role':removed})
    data = request.json
    roles[idx].update({k:data[k] for k in data if k in ['name','description','permissions']})
    # append audit log
    logs = db.get('audit_logs', [])
    uname = None
    try:
        user = next((u for u in db.get('users',[]) if u['id']==session.get('user_id')), None)
        uname = user.get('username') if user else session.get('name')
    except Exception:
        uname = session.get('name')
    logs.append({'user_id': session.get('user_id'), 'username': uname or 'unknown', 'permission': 'roles.update', 'path': request.path, 'method': request.method, 'time': datetime.now().isoformat()})
    db['audit_logs'] = logs
    save_data(db)
    return jsonify(roles[idx])


@rbac_bp.route('/users/<int:user_id>/roles', methods=['PUT'])
def assign_roles(user_id):
    db = load_data()
    user = next((u for u in db.get('users',[]) if u['id']==user_id), None)
    if not user:
        return jsonify({'error':'用户不存在'}), 404
    data = request.json
    user['roles'] = data.get('roles', [])
    # append audit log
    logs = db.get('audit_logs', [])
    uname = None
    try:
        actor = next((u for u in db.get('users',[]) if u['id']==session.get('user_id')), None)
        uname = actor.get('username') if actor else session.get('name')
    except Exception:
        uname = session.get('name')
    logs.append({'user_id': session.get('user_id'), 'username': uname or 'unknown', 'permission': 'roles.assign', 'path': request.path, 'method': request.method, 'time': datetime.now().isoformat()})
    db['audit_logs'] = logs
    save_data(db)
    return jsonify(user)


@rbac_bp.route('/audit_logs', methods=['GET'])
def audit_logs():
    db = load_data()
    logs = db.get('audit_logs', [])

    # Pagination and optional time filtering
    try:
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 20))
    except ValueError:
        return jsonify({'error': 'page and per_page must be integers'}), 400

    start = request.args.get('start_time')
    end = request.args.get('end_time')

    def in_range(item_time_str):
        try:
            t = datetime.fromisoformat(item_time_str)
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

    filtered = [l for l in logs if in_range(l.get('time', ''))] if (start or end) else list(logs)

    # sort descending by time
    try:
        filtered.sort(key=lambda x: x.get('time', ''), reverse=True)
    except Exception:
        pass

    total = len(filtered)
    total_pages = (total + per_page - 1) // per_page if per_page > 0 else 1
    if per_page <= 0:
        page_logs = filtered
    else:
        start_idx = (page - 1) * per_page
        page_logs = filtered[start_idx:start_idx + per_page]

    return jsonify({'items': page_logs, 'total': total, 'page': page, 'per_page': per_page, 'total_pages': total_pages})
