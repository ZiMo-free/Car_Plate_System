-- 数据库建表SQL

-- 创建数据库
CREATE DATABASE IF NOT EXISTS car_plate_system CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE car_plate_system;

-- 用户表，与 SQLAlchemy 模型保持一致
CREATE TABLE IF NOT EXISTS user (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    role ENUM('admin', 'user') DEFAULT 'user',
    login_fail_count INT DEFAULT 0,
    locked_until TIMESTAMP NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- 识别记录表
CREATE TABLE IF NOT EXISTS recognition_record (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    image_path VARCHAR(255) NOT NULL,
    plate_number VARCHAR(20) NOT NULL,
    confidence FLOAT NOT NULL,
    is_verified BOOLEAN DEFAULT FALSE,
    verified_plate_number VARCHAR(20),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES user(id) ON DELETE CASCADE
);

-- 系统配置表
CREATE TABLE IF NOT EXISTS system_config (
    id INT AUTO_INCREMENT PRIMARY KEY,
    config_key VARCHAR(50) NOT NULL UNIQUE,
    config_value VARCHAR(255) NOT NULL,
    description VARCHAR(255),
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- 插入默认配置，保留已有配置值
INSERT IGNORE INTO system_config (config_key, config_value, description) VALUES
('confidence_threshold', '0.7', '识别结果的最小置信度要求'),
('model_type', 'hyperlpr3', '识别模型类型：hyperlpr3 或 custom'),
('model_path', 'models/my_custom_plate_model.pth', '自定义车牌识别模型文件路径'),
('upload_folder', 'uploads', '上传文件保存目录'),
('record_retention_days', '30', '识别记录保存周期（天）'),
('password_min_length', '3', '密码最小长度'),
('max_login_fail_count', '5', '最大连续登录失败次数'),
('lock_duration_minutes', '30', '账户锁定时长（分钟）');

-- 管理员由应用首次启动时根据 ADMIN_PASSWORD 创建
