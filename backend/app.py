from app import app, db
from flask import render_template, send_from_directory, Response
import os

# 路由处理前端页面
@app.route('/')
def index():
    return render_template('login.html')

# 处理favicon.ico请求，避免500错误
@app.route('/favicon.ico')
def favicon():
    return Response(status=204)

# 处理HTML页面请求
@app.route('/<page>')
def serve_page(page):
    # 排除静态文件和特殊路径
    if page in ('favicon.ico', 'static', 'uploads', 'api'):
        return Response(status=404)
    if page.endswith('.html'):
        return render_template(page)
    else:
        return render_template(page + '.html')

# 处理admin页面请求
@app.route('/admin/')
def serve_admin_index():
    return render_template('admin/index.html')

# 处理admin页面请求
@app.route('/admin/<page>')
def serve_admin_page(page):
    if page.endswith('.html'):
        return render_template('admin/' + page)
    else:
        return render_template('admin/' + page + '.html')

# 处理静态文件请求
@app.route('/static/<path:path>')
def serve_static(path):
    return send_from_directory('app/static', path)

# 处理上传文件请求
@app.route('/uploads/<path:path>')
def serve_uploads(path):
    # 使用绝对路径来指定uploads目录
    uploads_dir = os.path.join(os.getcwd(), 'uploads')
    print(f"Serving file from: {os.path.join(uploads_dir, path)}")
    return send_from_directory(uploads_dir, path)

if __name__ == '__main__':
    # 创建数据库表
    with app.app_context():
        print('Creating database tables...')
        db.create_all()
        print('Database tables created successfully!')

        # 检查并添加新增的数据库字段
        from sqlalchemy import text
        try:
            # 检查 user 表是否有 login_fail_count 字段
            result = db.session.execute(text("SHOW COLUMNS FROM user LIKE 'login_fail_count'"))
            if not result.fetchone():
                print('Adding login_fail_count column to user table...')
                db.session.execute(text("ALTER TABLE user ADD COLUMN login_fail_count INTEGER DEFAULT 0"))
                db.session.commit()
                print('login_fail_count column added!')
            
            # 检查 user 表是否有 locked_until 字段
            result = db.session.execute(text("SHOW COLUMNS FROM user LIKE 'locked_until'"))
            if not result.fetchone():
                print('Adding locked_until column to user table...')
                db.session.execute(text("ALTER TABLE user ADD COLUMN locked_until TIMESTAMP NULL"))
                db.session.commit()
                print('locked_until column added!')
            
            print('Database schema updated successfully!')
        except Exception as e:
            print(f'Note: {e}')
        
        # 检查是否有管理员账户，如果没有则创建
        from app.models import User
        admin_user = User.query.filter_by(username='admin').first()
        if not admin_user:
            admin_password = os.environ.get('ADMIN_PASSWORD')
            if not admin_password or len(admin_password) < 12:
                raise RuntimeError('首次启动需要在 backend/.env 中设置至少12位的 ADMIN_PASSWORD')
            from app import bcrypt
            hashed_password = bcrypt.generate_password_hash(admin_password).decode('utf-8')
            admin_user = User(username='admin', password=hashed_password, role='admin')
            db.session.add(admin_user)
            db.session.commit()
            print('Admin user created successfully!')
        else:
            print('Admin user already exists.')
        
        # 检查并初始化系统配置项
        from app.models import SystemConfig
        configs = [
            {'config_key': 'confidence_threshold', 'config_value': '0.7', 'description': '识别结果的最小置信度要求'},
            {'config_key': 'model_type', 'config_value': 'hyperlpr3', 'description': '识别模型类型：hyperlpr3 或 custom'},
            {'config_key': 'model_path', 'config_value': 'models/my_custom_plate_model.pth', 'description': '自定义车牌识别模型文件路径'},
            {'config_key': 'upload_folder', 'config_value': 'uploads', 'description': '上传文件保存目录'},
            {'config_key': 'record_retention_days', 'config_value': '30', 'description': '识别记录保存周期（天）'},
            {'config_key': 'password_min_length', 'config_value': '3', 'description': '密码最小长度'},
            {'config_key': 'max_login_fail_count', 'config_value': '5', 'description': '最大连续登录失败次数'},
            {'config_key': 'lock_duration_minutes', 'config_value': '30', 'description': '账户锁定时长（分钟）'}
        ]
        
        for config_data in configs:
            config = SystemConfig.query.filter_by(config_key=config_data['config_key']).first()
            if not config:
                config = SystemConfig(**config_data)
                db.session.add(config)
                print(f'Created config: {config_data["config_key"]}')
            else:
                print(f'Config already exists: {config_data["config_key"]}')
        
        db.session.commit()
        print('System configs initialized successfully!')
    app.run(
        debug=os.environ.get('FLASK_DEBUG', '0') == '1',
        host=os.environ.get('HOST', '127.0.0.1'),
        port=int(os.environ.get('PORT', '5000'))
    )
