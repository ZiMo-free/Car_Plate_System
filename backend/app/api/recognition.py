from flask import Blueprint, request, jsonify
from app import db
from app.models import RecognitionRecord, User
from app.services.recognizer_manager import get_recognizer
import os
from werkzeug.utils import secure_filename
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime

recognition = Blueprint('recognition', __name__)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in {'png', 'jpg', 'jpeg', 'gif', 'mp4', 'avi'}

@recognition.route('/upload', methods=['POST'])
@jwt_required()
def upload_image():
    try:
        if 'file' not in request.files:
            return jsonify({'message': 'No file part'}), 400

        file = request.files['file']
        if file.filename == '':
            return jsonify({'message': 'No selected file'}), 400

        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            if not os.path.exists('uploads'):
                os.makedirs('uploads')
            filepath = os.path.join('uploads', filename)
            file.save(filepath)

            # 获取当前配置的识别器
            recognizer = get_recognizer()
            result = recognizer.recognize_image(filepath)

            user_id = int(get_jwt_identity())

            record = RecognitionRecord(
                user_id=user_id,
                image_path=filepath,
                plate_number=result['plate_number'],
                confidence=result['confidence']
            )
            db.session.add(record)
            db.session.commit()

            return jsonify({
                'plate_number': result['plate_number'],
                'confidence': result['confidence'],
                'record_id': record.id
            }), 200

        return jsonify({'message': 'File type not allowed'}), 400
    except Exception as e:
        print(f"Error in upload_image: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'message': f'Error: {str(e)}'}), 500

@recognition.route('/records', methods=['GET'])
@jwt_required()
def get_records():
    user_id = int(get_jwt_identity())
    user = User.query.get(user_id)
    if not user:
        return jsonify({'message': 'User not found'}), 404

    # 获取查询参数
    plate_number = request.args.get('plate_number', '')
    start_date = request.args.get('start_date', '')
    end_date = request.args.get('end_date', '')
    username_filter = request.args.get('username', '')

    # 构建基础查询
    if user.role == 'admin':
        query = RecognitionRecord.query
    else:
        query = RecognitionRecord.query.filter_by(user_id=user_id)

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
            # 结束时间加一天，包含当天
            from datetime import timedelta
            end_dt = end_dt + timedelta(days=1)
            query = query.filter(RecognitionRecord.created_at < end_dt)
        except ValueError:
            pass

    # 管理员按用户名筛选
    if user.role == 'admin' and username_filter:
        target_user = User.query.filter(User.username.like(f'%{username_filter}%')).first()
        if target_user:
            query = query.filter_by(user_id=target_user.id)

    # 分页参数
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 15, type=int)
    page = max(1, page)
    per_page = max(1, min(100, per_page))

    # 获取总数
    total = query.count()

    # 分页查询（按时间倒序）
    pagination = query.order_by(RecognitionRecord.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    result = []
    for record in pagination.items:
        record_user = User.query.get(record.user_id)
        username = record_user.username if record_user else 'Unknown'

        result.append({
            'id': record.id,
            'user_id': record.user_id,
            'username': username,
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
        'pages': pagination.pages,
        'per_page': per_page
    }), 200

@recognition.route('/records/<int:record_id>/verify', methods=['PUT'])
@jwt_required()
def verify_record(record_id):
    data = request.get_json()
    if not data or 'plate_number' not in data:
        return jsonify({'message': 'Missing plate number'}), 400

    record = db.session.get(RecognitionRecord, record_id)
    if not record:
        return jsonify({'message': 'Record not found'}), 404

    user = db.session.get(User, int(get_jwt_identity()))
    if not user:
        return jsonify({'message': 'User not found'}), 404
    if user.role != 'admin' and record.user_id != user.id:
        return jsonify({'message': '无权复核其他用户的记录'}), 403

    record.is_verified = True
    record.verified_plate_number = data['plate_number']
    db.session.commit()

    return jsonify({'message': 'Record verified successfully'}), 200

@recognition.route('/records/export', methods=['GET'])
@jwt_required()
def export_records():
    user_id = int(get_jwt_identity())
    user = User.query.get(user_id)
    if not user:
        return jsonify({'message': 'User not found'}), 404

    if user.role == 'admin':
        records = RecognitionRecord.query.all()
    else:
        records = RecognitionRecord.query.filter_by(user_id=user_id).all()

    import openpyxl
    import io
    import base64

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'Recognition Records'

    headers = ['ID', 'Username', 'Plate Number', 'Confidence', 'Verified', 'Verified Plate Number', 'Created At']
    for col, header in enumerate(headers, 1):
        ws.cell(row=1, column=col, value=header)

    for row, record in enumerate(records, 2):
        record_user = User.query.get(record.user_id)
        username = record_user.username if record_user else 'Unknown'

        ws.cell(row=row, column=1, value=record.id)
        ws.cell(row=row, column=2, value=username)
        ws.cell(row=row, column=3, value=record.plate_number)
        ws.cell(row=row, column=4, value=record.confidence)
        ws.cell(row=row, column=5, value=record.is_verified)
        ws.cell(row=row, column=6, value=record.verified_plate_number or '')
        ws.cell(row=row, column=7, value=record.created_at)

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    excel_data = base64.b64encode(output.getvalue()).decode('utf-8')

    return jsonify({'excel_data': excel_data}), 200
