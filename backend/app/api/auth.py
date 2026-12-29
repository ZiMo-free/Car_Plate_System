from flask import Blueprint, request, jsonify
from app import bcrypt, db
from app.models import User, SystemConfig
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from datetime import datetime, timedelta

auth = Blueprint('auth', __name__)

def get_config_value(key, default):
    config = SystemConfig.query.filter_by(config_key=key).first()
    return config.config_value if config else default

@auth.route('/register', methods=['POST'])
def register():
    data = request.get_json()
    if not data or 'username' not in data or 'password' not in data:
        return jsonify({'message': 'Missing required fields'}), 400

    if User.query.filter_by(username=data['username']).first():
        return jsonify({'message': 'Username already exists'}), 400

    min_length = int(get_config_value('password_min_length', '3'))
    if len(data['password']) < min_length:
        return jsonify({'message': f'密码长度不能少于{min_length}位'}), 400

    hashed_password = bcrypt.generate_password_hash(data['password']).decode('utf-8')
    new_user = User(username=data['username'], password=hashed_password)
    db.session.add(new_user)
    db.session.commit()

    return jsonify({'message': 'User created successfully'}), 201

@auth.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    if not data or 'username' not in data or 'password' not in data:
        return jsonify({'message': 'Missing required fields'}), 400

    user = User.query.filter_by(username=data['username']).first()
    
    max_fail_count = int(get_config_value('max_login_fail_count', '5'))
    lock_duration = int(get_config_value('lock_duration_minutes', '30'))

    if user:
        if user.locked_until and user.locked_until > datetime.now():
            remaining_time = (user.locked_until - datetime.now()).seconds // 60
            return jsonify({'message': f'账户已锁定，请{remaining_time}分钟后重试'}), 423

        if bcrypt.check_password_hash(user.password, data['password']):
            user.login_fail_count = 0
            user.locked_until = None
            db.session.commit()

            access_token = create_access_token(
                identity=str(user.id),
                additional_claims={'username': user.username, 'role': user.role}
            )
            return jsonify({
                'access_token': access_token,
                'user': {'id': user.id, 'username': user.username, 'role': user.role}
            }), 200

        user.login_fail_count += 1
        if user.login_fail_count >= max_fail_count:
            user.locked_until = datetime.now() + timedelta(minutes=lock_duration)
            db.session.commit()
            return jsonify({'message': f'连续登录失败{max_fail_count}次，账户已锁定{lock_duration}分钟'}), 423
        
        remaining = max_fail_count - user.login_fail_count
        db.session.commit()
        return jsonify({'message': f'用户名或密码错误，还剩{remaining}次尝试机会'}), 401

    return jsonify({'message': '用户名或密码错误'}), 401

@auth.route('/me', methods=['GET'])
@jwt_required()
def get_current_user():
    user_id = int(get_jwt_identity())
    user = User.query.get(user_id)
    if not user:
        return jsonify({'message': 'User not found'}), 404
    return jsonify({'id': user.id, 'username': user.username, 'role': user.role}), 200

@auth.route('/change-password', methods=['PUT'])
@jwt_required()
def change_password():
    data = request.get_json()
    if not data or 'old_password' not in data or 'new_password' not in data:
        return jsonify({'message': '缺少必要字段'}), 400

    old_password = data['old_password']
    new_password = data['new_password']

    min_length = int(get_config_value('password_min_length', '3'))
    if len(new_password) < min_length:
        return jsonify({'message': f'新密码长度不能少于{min_length}位'}), 400

    user_id = int(get_jwt_identity())
    user = User.query.get(user_id)

    if not user:
        return jsonify({'message': '用户不存在'}), 404

    if not bcrypt.check_password_hash(user.password, old_password):
        return jsonify({'message': '原密码错误'}), 401

    hashed_password = bcrypt.generate_password_hash(new_password).decode('utf-8')
    user.password = hashed_password
    db.session.commit()

    return jsonify({'message': '密码修改成功'}), 200
