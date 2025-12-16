from flask import Blueprint, request, jsonify, session
from werkzeug.security import generate_password_hash
import json
import os
import logging
from datetime import datetime
from config import Config

users_bp = Blueprint('users', __name__)

logger = logging.getLogger(__name__)
DATA_FILE = Config.DATA_FILE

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

@users_bp.route('/users', methods=['GET', 'POST'])
def users():
    if 'user_id' not in session:
        return jsonify({'error': '未登录'}), 401

    db = load_data()

    if request.method == 'GET':
        if session['role'] == 'teacher':
            # 教师可以看到所有用户
            return jsonify(db['users'])
        else:
            # 学生只能看到自己的信息
            user = next((u for u in db['users'] if u['id'] == session['user_id']), None)
            return jsonify([user] if user else [])

    if session['role'] != 'teacher':
        return jsonify({'error': '权限不足'}), 403

    data = request.json
    # 密码哈希处理
    if 'password' in data:
        data['password'] = generate_password_hash(data['password'])
    # 默认角色
    data.setdefault('roles', ['student'] if data.get('role')=='student' else ['teacher'])

    new_user = {
        'id': len(db['users']) + 1,
        'username': data['username'],
        'password': data['password'],
        'role': data['role'],
        'name': data['name'],
        'email': data.get('email', ''),
        'class': data.get('class', ''),
        'created_at': datetime.now().isoformat()
    }
    db['users'].append(new_user)
    save_data(db)
    return jsonify(new_user)

@users_bp.route('/users/<int:user_id>', methods=['PUT', 'DELETE'])
def user_detail(user_id):
    if 'user_id' not in session:
        return jsonify({'error': '未登录'}), 401

    db = load_data()
    user_index = next((i for i, u in enumerate(db['users']) if u['id'] == user_id), None)

    if user_index is None:
        return jsonify({'error': '用户不存在'}), 404

    if request.method == 'DELETE':
        if session['role'] != 'teacher':
            return jsonify({'error': '权限不足'}), 403
        deleted_user = db['users'].pop(user_index)
        save_data(db)
        return jsonify({'message': '用户已删除', 'user': deleted_user})

    if request.method == 'PUT':
        # 用户可以修改自己的信息，教师可以修改任何人的信息
        if session['user_id'] != user_id and session['role'] != 'teacher':
            return jsonify({'error': '权限不足'}), 403

        data = request.json
        for key, value in data.items():
            if key != 'id' and key != 'role':  # 不能修改ID和角色（除非是管理员）
                if key == 'password':
                    value = generate_password_hash(value)
                db['users'][user_index][key] = value

        save_data(db)
        return jsonify(db['users'][user_index])

@users_bp.route('/health', methods=['GET'])
def health_check():
    """健康检查端点"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'version': '1.0.0'
    })