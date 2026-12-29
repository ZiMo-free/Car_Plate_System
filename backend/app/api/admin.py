from flask import Blueprint, request, jsonify
from app import db, bcrypt
from app.models import User, RecognitionRecord, SystemConfig
from app.services.recognizer_manager import reload_recognizers
from flask_jwt_extended import verify_jwt_in_request, get_jwt_identity
from datetime import datetime, timedelta
import os

admin = Blueprint('admin', __name__)

@admin.before_request
def require_admin():
    if request.method == 'OPTIONS':
        return None

    verify_jwt_in_request()
    user = db.session.get(User, int(get_jwt_identity()))
    if not user:
        return jsonify({'message': '用户不存在'}), 404
    if user.role != 'admin':
        return jsonify({'message': '权限不足，只有管理员可以访问'}), 403
    return None

@admin.route('/users', methods=['GET'])
def get_users():
    try:
        users = User.query.all()
        result = []
        for user in users:
            result.append({
                'id': user.id,
                'username': user.username,
                'role': user.role,
                'created_at': user.created_at.isoformat()
            })
        
        return jsonify(result), 200
    except Exception as e:
        print(f"Error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'message': str(e)}), 500

@admin.route('/users/<int:user_id>', methods=['DELETE'])
def delete_user(user_id):
    user = User.query.get(user_id)
    if not user:
        return jsonify({'message': 'User not found'}), 404
    
    db.session.delete(user)
    db.session.commit()
    
    return jsonify({'message': 'User deleted successfully'}), 200

@admin.route('/users/<int:user_id>/reset-password', methods=['PUT'])
def reset_password(user_id):
    user = User.query.get(user_id)
    if not user:
        return jsonify({'message': 'User not found'}), 404
    
    data = request.get_json()
    new_password = data.get('password', '112233')
    
    if len(new_password) < 3:
        return jsonify({'message': '密码长度不能少于3位'}), 400
    
    hashed_password = bcrypt.generate_password_hash(new_password).decode('utf-8')
    user.password = hashed_password
    db.session.commit()
    
    return jsonify({'message': f'用户 {user.username} 的密码已重置成功'}), 200

@admin.route('/records', methods=['GET'])
def get_all_records():
    # 获取查询参数
    plate_number = request.args.get('plate_number', '')
    start_date = request.args.get('start_date', '')
    end_date = request.args.get('end_date', '')
    username_filter = request.args.get('username', '')

    # 构建基础查询
    query = RecognitionRecord.query

    # 按车牌号码模糊搜索
    if plate_number:
        query = query.filter(RecognitionRecord.plate_number.like(f'%{plate_number}%'))

    # 按开始时间筛选
    if start_date:
        try:
            start_dt = datetime.strptime(start_date, '%Y-%m-%d')
            query = query.filter(RecognitionRecord.created_at >= start_dt)
        except ValueError:
            pass

    # 按结束时间筛选
    if end_date:
        try:
            end_dt = datetime.strptime(end_date, '%Y-%m-%d')
            end_dt = end_dt + timedelta(days=1)
            query = query.filter(RecognitionRecord.created_at < end_dt)
        except ValueError:
            pass

    # 按用户名筛选
    if username_filter:
        target_user = User.query.filter(User.username.like(f'%{username_filter}%')).first()
        if target_user:
            query = query.filter_by(user_id=target_user.id)

    # 分页参数
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)

    # 获取总数
    total = query.count()

    # 分页查询
    pagination = query.order_by(RecognitionRecord.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    result = []
    for record in pagination.items:
        result.append({
            'id': record.id,
            'user_id': record.user_id,
            'username': record.user.username,
            'image_path': record.image_path,
            'plate_number': record.plate_number,
            'confidence': record.confidence,
            'is_verified': record.is_verified,
            'verified_plate_number': record.verified_plate_number,
            'created_at': record.created_at.isoformat()
        })

    return jsonify({
        'records': result,
        'total': total,
        'page': page,
        'per_page': per_page,
        'pages': pagination.pages
    }), 200

@admin.route('/records/<int:record_id>', methods=['DELETE'])
def delete_record(record_id):
    record = RecognitionRecord.query.get(record_id)
    if not record:
        return jsonify({'message': 'Record not found'}), 404
    
    db.session.delete(record)
    db.session.commit()
    
    return jsonify({'message': 'Record deleted successfully'}), 200

@admin.route('/config', methods=['GET'])
def get_config():
    configs = SystemConfig.query.all()
    result = {}
    for config in configs:
        result[config.config_key] = {
            'value': config.config_value,
            'description': config.description
        }
    
    return jsonify(result), 200

@admin.route('/config/<config_key>', methods=['PUT'])
def update_config(config_key):
    data = request.get_json()
    if not data or 'value' not in data:
        return jsonify({'message': 'Missing value'}), 400
    
    config = SystemConfig.query.filter_by(config_key=config_key).first()
    if not config:
        return jsonify({'message': 'Config not found'}), 404
    
    config.config_value = data['value']
    db.session.commit()
    
    # 如果更新的是模型相关配置，重新加载识别器
    if config_key in ['model_type', 'model_path']:
        reload_recognizers()

    return jsonify({'message': 'Config updated successfully'}), 200

@admin.route('/cleanup', methods=['POST'])
def cleanup_expired_records():
    config = SystemConfig.query.filter_by(config_key='record_retention_days').first()
    retention_days = int(config.config_value) if config else 30

    cutoff_date = datetime.now() - timedelta(days=retention_days)
    
    expired_records = RecognitionRecord.query.filter(
        RecognitionRecord.created_at < cutoff_date
    ).all()

    deleted_count = 0
    for record in expired_records:
        try:
            if record.image_path and os.path.exists(record.image_path):
                os.remove(record.image_path)
            db.session.delete(record)
            deleted_count += 1
        except Exception as e:
            print(f"Error deleting record {record.id}: {e}")

    db.session.commit()

    return jsonify({
        'message': f'清理完成，共删除{deleted_count}条过期记录',
        'deleted_count': deleted_count
    }), 200

@admin.route('/unlock-user/<int:user_id>', methods=['PUT'])
def unlock_user(user_id):
    user = User.query.get(user_id)
    if not user:
        return jsonify({'message': '用户不存在'}), 404
    
    user.login_fail_count = 0
    user.locked_until = None
    db.session.commit()
    
    return jsonify({'message': f'用户 {user.username} 已解锁'}), 200
