from flask import Blueprint, request, jsonify, session
from werkzeug.security import check_password_hash
import json
import os
import logging

auth_bp = Blueprint('auth', __name__)

logger = logging.getLogger(__name__)

DATA_FILE = 'data.json'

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

@auth_bp.route('/login', methods=['POST'])
def login():
    try:
        data = request.json
        username = data.get('username')
        password = data.get('password')

        logger.info(f"Login attempt: {username}")

        db = load_data()
        user = next((u for u in db['users'] if u['username'] == username), None)

        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['role'] = user['role']
            session['name'] = user['name']
            # Ensure user has roles array for RBAC
            if 'roles' not in user:
                user['roles'] = [user['role']]
                db = load_data()
                for i,u in enumerate(db['users']):
                    if u['id']==user['id']:
                        db['users'][i]=user
                        break
                save_data(db)
            logger.info(f"Login successful: {user['username']}")
            return jsonify({'success': True, 'user': user})

        logger.warning(f"Login failed for user: {username}")
        return jsonify({'success': False, 'message': '用户名或密码错误'})
    except Exception as e:
        logger.error(f"Login error: {str(e)}")
        return jsonify({'success': False, 'message': '登录过程中发生错误'}), 500

@auth_bp.route('/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'success': True})

@auth_bp.route('/current_user', methods=['GET'])
def current_user():
    if 'user_id' in session:
        return jsonify({
            'id': session['user_id'],
            'role': session['role'],
            'name': session['name']
        })
    return jsonify({'error': '未登录'}), 401