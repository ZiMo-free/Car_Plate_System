# 智能车牌识别管理系统

一个基于 Flask 的车牌识别与记录管理 Web 系统，支持图片识别、视频截帧识别、记录查询复核、用户与系统配置管理。

> **本项目为本科毕业设计作品**，用于学习与答辩演示。代码侧重功能完整与思路清晰，未做生产级加固，请勿直接用于线上环境。

---

## 目录

- [项目简介](#项目简介)
- [关于本项目（毕业设计声明）](#关于本项目毕业设计声明)
- [功能特性](#功能特性)
- [技术栈](#技术栈)
- [系统架构](#系统架构)
- [目录结构](#目录结构)
- [快速开始](#快速开始)
- [配置说明](#配置说明)
- [系统配置项](#系统配置项)
- [使用流程](#使用流程)
- [API 接口](#api-接口)
- [数据库设计](#数据库设计)
- [识别模型](#识别模型)
- [自动化测试](#自动化测试)
- [已知限制](#已知限制)
- [后续可改进方向](#后续可改进方向)

---

## 项目简介

系统面向"车牌识别 + 识别记录管理"这一场景，把识别算法包在一个完整的 Web 应用里：普通用户上传图片得到车牌号，识别结果落库后可查询、复核、导出；管理员可以管理用户、查看全部记录、调整系统配置。

默认使用开源库 **HyperLPR3** 做识别，同时保留了一条"自己训练模型"的路径（PyTorch + CCPD 数据集），可以通过后台配置在两种识别方式之间切换。

---

## 关于本项目（毕业设计声明）

- 这是一个**普通的本科毕业设计项目**，不是商业产品，也没有经过生产环境检验。
- 代码组织、注释、文档都以"便于理解与答辩讲解"为目标，存在学生项目中常见的简化处理（详见 [已知限制](#已知限制)）。
- 安全性做了基础但必要的处理：密码 Bcrypt 哈希、JWT 登录鉴权、后台接口管理员校验、登录失败锁定、识别记录归属校验。但**没有**做 HTTPS、限流、审计日志、密钥托管等生产级能力。
- 数据库账号、JWT 密钥等敏感信息通过本地 `.env` 提供，不进入版本库。
- 欢迎用于学习和二次开发，但请自行评估风险，**不建议直接部署为对外服务**。

---

## 功能特性

### 用户端

| 功能 | 说明 |
|---|---|
| 注册 / 登录 | 用户名密码注册登录，登录后签发 JWT |
| 图片识别 | 上传单张车牌图片，返回车牌号与置信度 |
| 视频截帧识别 | 在浏览器播放视频、截取当前帧后走同一识别接口 |
| 记录查询 | 按车牌号、日期范围搜索，分页浏览自己的识别记录 |
| 人工复核 | 对识别结果进行人工修正，保存修正后的车牌号 |
| 导出 Excel | 将识别记录导出为 `.xlsx` 文件 |
| 修改密码 | 校验原密码后修改，新密码长度受系统配置约束 |

### 管理端

| 功能 | 说明 |
|---|---|
| 用户管理 | 查看用户列表、删除普通用户、重置密码、解锁被锁定账户 |
| 记录管理 | 查看全部用户的识别记录，按条件筛选、分页、删除 |
| 系统配置 | 修改识别模型类型、模型路径、登录安全策略、记录保留天数等 |
| 数据清理 | 按保留天数删除过期记录及其图片文件 |

### 安全机制

- 密码使用 **Bcrypt** 加盐哈希存储，不保存明文。
- 接口使用 **JWT** 鉴权，Token 过期或非法时返回统一的 401 提示。
- 后台接口在 Blueprint 入口统一校验 **登录态 + 管理员角色**，普通用户访问一律 403。
- 登录连续失败达到阈值后锁定账户一段时间。
- 复核接口校验记录归属：普通用户只能复核自己的记录，管理员不受限。

---

## 技术栈

| 层级 | 技术 | 用途 |
|---|---|---|
| 后端框架 | Flask | Web 服务、路由、模板渲染 |
| 数据库 | MySQL 8.0+ | 数据持久化 |
| ORM | Flask-SQLAlchemy | 表结构定义与查询 |
| 认证 | Flask-JWT-Extended | 登录鉴权 |
| 密码加密 | Flask-Bcrypt | 密码哈希 |
| 跨域 | Flask-CORS | 接口跨域支持 |
| 车牌识别 | HyperLPR3 | 默认识别引擎 |
| 深度学习 | PyTorch + torchvision | 自训练模型推理与训练 |
| 图像处理 | OpenCV + NumPy | 读写图片、预处理 |
| 表格导出 | openpyxl | 生成 Excel |
| 配置管理 | python-dotenv | 读取 `.env` |
| 前端 | Bootstrap 5 + 原生 JS | 页面与交互 |

---

## 系统架构

```
浏览器页面（templates + static/js）
        │  fetch + JWT
        ▼
接口层  app/api/        auth / recognition / admin
        ▼
服务层  app/services/   recognizer_manager → HyperLPR3 或自定义模型
        ▼
数据层  app/models/     User / RecognitionRecord / SystemConfig  → MySQL
        │
        └── uploads/    上传图片与识别记录图片
```

关键设计点：

- `recognizer_manager` 是单例，每次取识别器时读取数据库里的 `model_type`，决定使用 HyperLPR3 还是自定义模型，并缓存已加载的实例。
- 修改 `model_type` 或 `model_path` 后会自动重新加载识别器，无需重启服务。
- 应用是模块级单例（`from app import app, db`），不是标准的 Flask 工厂函数写法。

---

## 目录结构

```
Car_Plate_System/
├── backend/                    后端主目录
│   ├── app.py                  程序入口：建表、初始化、注册页面路由、启动
│   ├── config.py               从 .env 读取配置
│   ├── requirements.txt        Python 依赖
│   ├── .env                    本机配置（不提交）
│   ├── .env.example            配置模板
│   ├── app/
│   │   ├── __init__.py         创建 Flask 实例、装配扩展、注册蓝图
│   │   ├── api/                auth.py / recognition.py / admin.py
│   │   ├── services/           plate_recognizer / custom_plate_recognizer / recognizer_manager
│   │   ├── models/             models.py（三张表定义）
│   │   ├── templates/          HTML 页面
│   │   ├── static/             CSS 与 JS
│   │   └── utils/              通用工具函数（历史遗留，未被调用）
│   ├── tests/                  单元测试
│   ├── uploads/                上传图片存放目录
│   └── instance/               遗留的 SQLite 文件（当前未使用）
├── models/                     网络结构定义与权重文件
│   ├── plate_recognition_model.py
│   ├── lprnet.py
│   └── *.pth
├── database/schema.sql         MySQL 建库建表脚本
├── data/sample_labels.txt      训练标签格式示例
├── docs/                       设计说明书与完整技术文档
├── frontend/                   旧版前端副本（未被引用）
├── train_plate_model.py        模型训练脚本
├── convert_ccpd.py             CCPD 数据集转换脚本
├── test_model.py               模型自检脚本
├── check_chars.py              字符集调试脚本
├── run.bat / run.sh / 启动系统.bat   启动脚本
└── .gitignore
```

> 说明：`frontend/`、`backend/templates/`、`backend/static/` 都是早期版本的副本，实际生效的是 `backend/app/templates` 与 `backend/app/static`。保留它们只是为了记录开发过程。

---

## 快速开始

### 1. 环境要求

- Python 3.10 及以上（开发环境为 3.12）
- MySQL 8.0 及以上
- 可选：NVIDIA 显卡 + CUDA（加速自定义模型推理与训练）

### 2. 获取代码

```bash
git clone git@github.com:ZiMo-free/Car_Plate_System.git
cd Car_Plate_System
```

### 3. 准备数据库

执行建表脚本：

```bash
mysql -u root -p < database/schema.sql
```

也可以只创建空库，表会在程序启动时由 `db.create_all()` 自动创建：

```sql
CREATE DATABASE car_plate_system CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 4. 安装依赖

```bash
cd backend
pip install -r requirements.txt
```

### 5. 配置环境变量

复制模板并填写：

```bash
cp .env.example .env
```

至少需要设置 `SECRET_KEY`、`JWT_SECRET_KEY`、`DATABASE_URL`、`ADMIN_PASSWORD` 四项，缺少前两项或数据库地址时程序会直接报错退出。

### 6. 启动

Windows 一键启动（自动打开浏览器）：

```bash
启动系统.bat
```

或手动启动：

```bash
cd backend
python app.py
```

访问地址：`http://127.0.0.1:5000`

### 7. 首次登录

首次启动会读取 `.env` 中的 `ADMIN_PASSWORD` 创建管理员账号：

- 账号：`admin`
- 密码：`.env` 中 `ADMIN_PASSWORD` 的值（要求至少 12 位）

> 如果数据库中已存在 admin 账号，启动时**不会**覆盖其密码。

---

## 配置说明

### `.env` 配置项

| 变量 | 必填 | 说明 |
|---|---|---|
| `SECRET_KEY` | 是 | Flask 会话密钥，建议 32 位以上随机字符串 |
| `JWT_SECRET_KEY` | 否 | JWT 签名密钥，未设置时回退使用 `SECRET_KEY` |
| `DATABASE_URL` | 是 | 数据库连接串，如 `mysql+pymysql://user:password@localhost/car_plate_system` |
| `ADMIN_PASSWORD` | 首次启动必填 | 初始管理员密码，至少 12 位 |
| `FLASK_DEBUG` | 否 | `1` 开启调试模式，默认 `0` 关闭 |
| `HOST` | 否 | 监听地址，默认 `127.0.0.1` |
| `PORT` | 否 | 监听端口，默认 `5000` |

生成随机密钥：

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

---

## 系统配置项

以下配置保存在数据库 `system_config` 表中，可在后台"系统配置"页面修改：

| 配置键 | 默认值 | 说明 | 是否生效 |
|---|---|---|---|
| `model_type` | `hyperlpr3` | 识别引擎：`hyperlpr3` 或 `custom` | 是，切换后立即重载识别器 |
| `model_path` | `models/my_custom_plate_model.pth` | 自定义模型权重路径 | 是 |
| `record_retention_days` | `30` | 记录保留天数 | 是，用于数据清理 |
| `password_min_length` | `3` | 注册与改密的密码最小长度 | 是 |
| `max_login_fail_count` | `5` | 连续登录失败上限 | 是 |
| `lock_duration_minutes` | `30` | 账户锁定时长（分钟） | 是 |
| `confidence_threshold` | `0.7` | 识别置信度阈值 | **否**，仅存储与展示，当前识别器内部固定为 0.5 |
| `upload_folder` | `uploads` | 上传目录 | **否**，仅存储与展示，实际上传路径在代码中固定 |

---

## 使用流程

### 图片识别

```
选择图片 → POST /api/recognition/upload（携带 JWT）
        → 校验文件类型并保存到 uploads/
        → 按 model_type 取识别器并推理
        → 写入 recognition_record 表
        → 返回 plate_number、confidence、record_id
```

### 视频截帧识别

浏览器播放本地视频 → 点击"截取当前帧"把画面画到 Canvas → 转成 Blob → **复用同一个上传识别接口**。后端不处理视频流，只处理单张图片。

### 人工复核

用户在记录页点击"复核"，填写正确的车牌号 → 调用复核接口 → 后端校验该记录是否属于当前用户（管理员不受限）→ 更新 `is_verified` 与 `verified_plate_number`。

---

## API 接口

### 认证 `/api/auth`

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/register` | 用户注册 |
| POST | `/login` | 登录，返回 `access_token` |
| GET | `/me` | 获取当前登录用户信息 |
| PUT | `/change-password` | 修改密码 |

### 识别 `/api/recognition`

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/upload` | 上传图片并识别 |
| GET | `/records` | 分页查询识别记录（普通用户仅限自己） |
| PUT | `/records/{id}/verify` | 复核记录（校验归属） |
| GET | `/records/export` | 导出识别记录为 Excel（Base64 返回） |

### 管理 `/api/admin`

所有接口均需管理员身份，未登录返回 401，非管理员返回 403。

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/users` | 用户列表 |
| DELETE | `/users/{id}` | 删除用户 |
| PUT | `/users/{id}/reset-password` | 重置用户密码 |
| PUT | `/unlock-user/{id}` | 解除账户锁定 |
| GET | `/records` | 全部识别记录 |
| DELETE | `/records/{id}` | 删除记录 |
| GET | `/config` | 读取系统配置 |
| PUT | `/config/{key}` | 更新单项配置 |
| POST | `/cleanup` | 清理过期记录与图片 |

### 页面路由

| 路径 | 页面 |
|---|---|
| `/`、`/login.html` | 登录页 |
| `/index.html` | 识别主页 |
| `/records.html` | 我的识别记录 |
| `/admin/`、`/admin/users.html`、`/admin/records.html`、`/admin/config.html` | 后台页面 |
| `/uploads/<path>` | 访问上传的图片 |
| `/static/<path>` | 静态资源 |

认证方式：请求头携带 `Authorization: Bearer <access_token>`。

---

## 数据库设计

### `user` 用户表

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | INT | 主键 |
| `username` | VARCHAR(50) | 用户名，唯一 |
| `password` | VARCHAR(255) | Bcrypt 哈希 |
| `role` | ENUM | `admin` / `user` |
| `login_fail_count` | INT | 连续登录失败次数 |
| `locked_until` | TIMESTAMP | 锁定截止时间，空表示未锁定 |
| `created_at` / `updated_at` | TIMESTAMP | 创建与更新时间 |

### `recognition_record` 识别记录表

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | INT | 主键 |
| `user_id` | INT | 关联 `user.id` |
| `image_path` | VARCHAR(255) | 图片相对路径 |
| `plate_number` | VARCHAR(20) | 识别出的车牌号 |
| `confidence` | FLOAT | 置信度 |
| `is_verified` | BOOLEAN | 是否已人工复核 |
| `verified_plate_number` | VARCHAR(20) | 复核后的车牌号 |
| `created_at` | TIMESTAMP | 识别时间 |

### `system_config` 系统配置表

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | INT | 主键 |
| `config_key` | VARCHAR(50) | 配置键，唯一 |
| `config_value` | VARCHAR(255) | 配置值 |
| `description` | VARCHAR(255) | 配置说明 |
| `updated_at` | TIMESTAMP | 更新时间 |

---

## 识别模型

### 默认方案：HyperLPR3

开箱即用，无需额外训练。对整张图片直接做车牌检测与字符识别，返回车牌号与置信度。适合演示与快速验证。

### 可选方案：自训练模型

项目里保留了一套从数据集到训练的完整链路：

```
CCPD 数据集
   │ convert_ccpd.py    解析文件名得到车牌号，切分训练/验证集
   ▼
D:/plate_data/train|val/{images,labels.txt}
   │ train_plate_model.py   训练 8 位字符分类网络
   ▼
models/my_custom_plate_model.pth
   │ 后台上传配置：model_type=custom，model_path 指向该文件
   ▼
自定义模型识别
```

自定义模型的思路是：把整张图缩放到 128×128，用卷积网络输出 8 个字符位的分类结果，再由 `CharMapper` 按"7 位蓝牌 / 8 位绿牌"规则解码成车牌号。

**注意事项**

- 权重必须与 `models/plate_recognition_model.py` 中的网络结构完全一致，否则加载会直接报错（不会静默使用随机权重）。
- 仓库中现有的 `plate_recognition_model.pth`（LPRNet 结构）与 `my_custom_plate_model_old.pth`（65 类）都与当前网络不匹配，**因此切换为 `custom` 会报错**。如需使用自定义模式，请先用 `train_plate_model.py` 重新训练。
- 自定义模型的置信度来自 Softmax 概率，是真实的模型输出，不是固定值。

---

## 自动化测试

`backend/tests/` 下包含 8 个单元测试，使用内存 SQLite，不会影响真实 MySQL 数据：

```bash
cd backend
python -m unittest discover -s tests -v
```

覆盖内容：

| 测试文件 | 用例数 | 覆盖点 |
|---|---|---|
| `test_permissions.py` | 6 | 后台接口未登录返回 401、非管理员返回 403、管理员放行、记录归属校验（他人 403 / 本人 200 / 管理员 200） |
| `test_custom_recognizer.py` | 2 | 模型文件缺失时抛出异常、置信度来自 Softmax 而非固定 1.0 |

---

## 已知限制

作为毕业设计项目，以下问题已知但未处理：

1. **部分系统配置项未生效**：`confidence_threshold` 与 `upload_folder` 只存在数据库中供页面展示，识别器内部阈值固定为 0.5，上传目录在代码里写死为 `uploads`。
2. **仓库中的自定义权重不可用**：两个 `.pth` 都与当前网络结构不匹配，`custom` 模式需要重新训练后使用。
3. **存在重复的旧代码**：`frontend/`、`backend/templates/`、`backend/static/` 是早期副本；`app/utils/utils.py` 的函数未被任何业务代码调用。
4. **单机单进程**：使用 Flask 内置服务器，未接入 Gunicorn/uWSGI，也未做容器化。
5. **无数据库迁移工具**：表结构变更靠启动脚本里的 `ALTER TABLE` 补丁，未使用 Alembic。
6. **无请求限流与审计日志**：除登录失败锁定外，没有接口级限流，也没有操作审计记录。
7. **视频识别是截帧方案**：不做视频流解码与逐帧跟踪。

---

## 后续可改进方向

- 让 `confidence_threshold` 真正参与识别过滤，或在前端展示为可调参数。
- 清理重复的前端副本与未使用的工具模块，统一目录结构。
- 引入 Flask 蓝图工厂函数写法，便于测试与扩展。
- 增加 Alembic 数据库迁移、Gunicorn 部署配置与 Dockerfile。
- 补充识别记录的可视化统计（按日期、按车牌前缀）。
- 支持批量上传与识别进度展示。

---

## 说明

本项目为个人本科毕业设计成果，代码与文档均为学习与实践用途。如用于课程参考，请遵循所在学校的学术规范。

第三方组件版权归各自作者所有：Flask、SQLAlchemy、HyperLPR3、PyTorch、Bootstrap 等。
