import os
import json
import base64

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in {'png', 'jpg', 'jpeg', 'gif', 'mp4', 'avi'}

def save_file(file, upload_folder):
    if not os.path.exists(upload_folder):
        os.makedirs(upload_folder)
    
    filename = secure_filename(file.filename)
    filepath = os.path.join(upload_folder, filename)
    file.save(filepath)
    return filepath

def secure_filename(filename):
    import re
    filename = re.sub(r'[^a-zA-Z0-9_.]', '_', filename)
    return filename

def json_response(data, status_code=200):
    return json.dumps(data), status_code, {'Content-Type': 'application/json'}
