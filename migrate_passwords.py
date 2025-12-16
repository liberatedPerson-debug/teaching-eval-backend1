#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
密码迁移脚本：将明文密码转换为哈希密码
"""
import json
import os
from werkzeug.security import generate_password_hash

DATA_FILE = 'data.json'

def migrate_passwords():
    if not os.path.exists(DATA_FILE):
        print("数据文件不存在")
        return

    with open(DATA_FILE, 'r', encoding='utf-8') as f:
        data = json.load(f)

    updated = False
    for user in data.get('users', []):
        password = user.get('password', '')
        # 检查是否已经是哈希密码（哈希密码通常以特定前缀开头）
        if not password.startswith('pbkdf2:sha256:'):
            hashed_password = generate_password_hash(password)
            user['password'] = hashed_password
            updated = True
            print(f"更新用户 {user['username']} 的密码")

    if updated:
        with open(DATA_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print("密码迁移完成")
    else:
        print("没有需要迁移的密码")

if __name__ == '__main__':
    migrate_passwords()