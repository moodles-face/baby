# 婴儿情绪监测系统

一个完整的婴儿情绪监测系统，支持图片检测、视频检测、摄像头实时监测，并通过邮件推送负面情绪通知。

## 功能特性

### Web端功能
1. **图片检测**：上传婴儿图片进行情绪分析
2. **视频检测**：上传婴儿视频进行多帧情绪分析
3. **摄像头监测**：实时监控婴儿状态，定期捕获画面分析
4. **状态时间线**：查看摄像头监测的历史记录和情绪趋势，支持多选、导出、删除
5. **历史记录**：查看图片和视频检测的历史数据，支持多选、导出、删除
6. **邮件通知**：检测到负面情绪时自动发送邮件通知

## 技术栈

### 后端技术
| 技术 | 说明 |
|------|------|
| Python 3.12+ | 编程语言 |
| Flask | Web框架，提供RESTful API |
| SQLite | 轻量级数据库，存储检测记录 |
| LangChain | 大模型调用框架 |
| OpenAI API | 兼容OpenAI接口的大模型API |
| 阿里云通义千问 | 默认使用的视觉语言模型 |
| SMTP | 邮件发送服务 |
| Pillow (PIL) | 图像处理库 |
| OpenCV | 视频帧提取 |

### 前端技术
| 技术 | 说明 |
|------|------|
| HTML5 | 页面结构 |
| CSS3 | 样式设计，渐变背景，响应式布局 |
| JavaScript (ES6+) | 前端交互逻辑 |
| WebRTC | 浏览器摄像头访问 |
| Fetch API | 异步HTTP请求 |
| Canvas API | 图像捕获和处理 |

### 项目结构
```
Baby/
├── core/                    # 核心业务模块
│   ├── analyzer.py         # 大模型分析器
│   ├── camera_monitoring.py # 摄像头监测服务
│   ├── database.py         # 数据库管理
│   ├── detection_state.py  # 检测状态管理
│   ├── email_service.py    # 邮件服务
│   ├── history_service.py  # 历史记录服务
│   ├── notification_service.py # 通知服务
│   └── timeline_service.py # 时间线服务
├── web/                     # Web前端
│   ├── static/
│   │   ├── css/
│   │   │   └── style.css   # 样式文件
│   │   └── js/
│   │       ├── script.js   # 主脚本
│   │       └── diagnostics.js # 诊断脚本
│   └── templates/
│       ├── index.html      # 主页面
│       └── camera_test.html # 摄像头测试页
├── utils/                   # 工具模块
│   ├── image_utils.py      # 图像处理工具
│   └── video_utils.py      # 视频处理工具
├── main.py                  # Flask应用入口
├── config.py                # 配置管理
├── requirements.txt         # Python依赖
├── .env                     # 环境变量配置
├── .env.example             # 环境变量示例
└── README.md                # 项目说明
```

## 部署指南

### 方式一：本地开发部署

#### 1. 环境要求
- Python 3.12 或更高版本
- pip 包管理器

#### 2. 克隆项目
```bash
git clone <repository-url>
cd Baby
```

#### 3. 创建虚拟环境
```bash
# Windows
python -m venv .venv
.venv\Scripts\activate

# Linux/Mac
python3 -m venv .venv
source .venv/bin/activate
```

#### 4. 安装依赖
```bash
pip install -r requirements.txt
```

#### 5. 配置环境变量
复制 `.env.example` 为 `.env` 并配置：
```bash
cp .env.example .env  # Linux/Mac
copy .env.example .env  # Windows
```

编辑 `.env` 文件：
```env
# 大模型API配置
DASHSCOPE_API_KEY=your_api_key_here
DASHSCOPE_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
MODEL_NAME=qwen3.5-flash

# 应用配置
APP_HOST=0.0.0.0
APP_PORT=8080
DEBUG=True

# 上传配置
MAX_UPLOAD_SIZE=104857600
ALLOWED_EXTENSIONS=jpg,jpeg,png,gif,bmp,webp,mp4,avi,mov,mkv

# 邮件通知配置
SMTP_SERVER=smtp.qq.com
SMTP_PORT=465
SMTP_USERNAME=your_email@qq.com
SMTP_PASSWORD=your_smtp_authorization_code
NOTIFICATION_EMAILS=receiver@example.com
```

#### 6. 启动服务
```bash
python main.py
```

访问 http://localhost:8080

---

### 方式二：生产环境部署

#### 1. 使用 Gunicorn (Linux/Mac)
```bash
# 安装Gunicorn
pip install gunicorn

# 启动服务（4个工作进程）
gunicorn -w 4 -b 0.0.0.0:8080 main:app
```

#### 2. 使用 Waitress (Windows)
```bash
# 安装Waitress
pip install waitress

# 创建启动脚本 run_server.py
```

```python
from waitress import serve
from main import app

if __name__ == '__main__':
    print("启动生产服务器: http://0.0.0.0:8080")
    serve(app, host='0.0.0.0', port=8080)
```

```bash
python run_server.py
```

#### 3. 使用 Docker
创建 `Dockerfile`：
```dockerfile
FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8080

CMD ["python", "main.py"]
```

构建并运行：
```bash
# 构建镜像
docker build -t baby-monitor .

# 运行容器
docker run -d -p 8080:8080 --env-file .env baby-monitor
```

---

### 方式三：其他电脑部署

#### 步骤1：准备项目文件
将整个项目文件夹复制到目标电脑，或使用Git克隆：
```bash
git clone <repository-url>
cd Baby
```

#### 步骤2：安装Python
确保目标电脑已安装 Python 3.12+：
```bash
python --version
```

如果没有安装，从 [Python官网](https://www.python.org/downloads/) 下载安装。

#### 步骤3：创建虚拟环境
```bash
python -m venv .venv

# Windows激活
.venv\Scripts\activate

# Linux/Mac激活
source .venv/bin/activate
```

#### 步骤4：安装依赖
```bash
pip install -r requirements.txt
```

#### 步骤5：配置环境变量
1. 复制 `.env.example` 为 `.env`
2. 编辑 `.env` 文件，填入你的配置：
   - **API密钥**：从阿里云DashScope获取
   - **邮件配置**：配置SMTP服务

#### 步骤6：启动服务
```bash
python main.py
```

#### 步骤7：访问服务
- 本机访问：http://localhost:8080
- 局域网访问：http://<你的IP地址>:8080

查看本机IP地址：
```bash
# Windows
ipconfig

# Linux/Mac
ifconfig
```

#### 步骤8：设置开机自启（可选）

**Windows - 使用任务计划程序：**
1. 打开"任务计划程序"
2. 创建基本任务
3. 触发器：计算机启动时
4. 操作：启动程序
   - 程序：`python.exe` 的完整路径
   - 参数：`main.py`
   - 起始位置：项目目录

**Linux - 使用 systemd：**
创建服务文件 `/etc/systemd/system/baby-monitor.service`：
```ini
[Unit]
Description=Baby Monitor Service
After=network.target

[Service]
Type=simple
User=your_username
WorkingDirectory=/path/to/Baby
ExecStart=/path/to/Baby/.venv/bin/python main.py
Restart=always

[Install]
WantedBy=multi-user.target
```

启用服务：
```bash
sudo systemctl enable baby-monitor
sudo systemctl start baby-monitor
```

---

## 使用说明

### Web端使用

#### 图片检测
1. 点击"图片检测"标签
2. 上传婴儿图片或拖拽图片到上传区域
3. 点击"开始分析"按钮
4. 查看分析结果

#### 视频检测
1. 点击"视频检测"标签
2. 上传婴儿视频
3. 点击"开始分析"按钮
4. 查看多帧分析结果

#### 摄像头监测
1. 点击"摄像头监测"标签
2. 点击"开启摄像头监测"按钮
3. 设置捕获间隔（默认30秒）
4. 系统会定期捕获画面并分析
5. 检测到负面情绪时会发送邮件通知

#### 状态时间线
1. 点击"状态时间线"标签
2. 查看摄像头监测的历史记录
3. 查看情绪统计和趋势
4. 支持多选记录进行导出或删除
   - 点击复选框选择记录
   - 点击"全选"选择所有记录
   - 点击"导出选中"导出为JSON或CSV格式
   - 点击"删除选中"删除选中的记录

#### 历史记录
1. 点击"历史记录"标签
2. 选择查看图片或视频检测记录
3. 查看检测统计和详细记录
4. 支持多选记录进行导出或删除

### 邮件通知配置

#### 1. 获取SMTP授权码（以QQ邮箱为例）
1. 登录QQ邮箱 → 设置 → 账户
2. 找到"POP3/IMAP/SMTP/Exchange/CardDAV/CalDAV服务"
3. 开启"POP3/SMTP服务"
4. 点击"生成授权码"，验证后获得16位授权码

#### 2. 配置.env文件
```env
# 邮件通知配置
SMTP_SERVER=smtp.qq.com          # SMTP服务器地址
SMTP_PORT=465                     # SMTP端口
SMTP_USERNAME=your_email@qq.com   # 发件人邮箱
SMTP_PASSWORD=xxxxxxxxxxxx        # SMTP授权码（不是邮箱密码）
NOTIFICATION_EMAILS=receiver@example.com  # 接收通知的邮箱（多个用逗号分隔）
```

#### 3. 常用邮箱SMTP配置

| 邮箱 | SMTP服务器 | 端口 | 说明 |
|------|-----------|------|------|
| QQ邮箱 | smtp.qq.com | 465 | 需要授权码 |
| 163邮箱 | smtp.163.com | 465 | 需要授权码 |
| Gmail | smtp.gmail.com | 587 | 需要应用专用密码 |
| Outlook | smtp.office365.com | 587 | 需要应用专用密码 |

#### 4. 测试邮件配置
启动服务后，访问以下API测试邮件配置：
```
POST http://localhost:8080/api/email/test
Content-Type: application/json

{
  "email": "test@example.com"
}
```

#### 5. 通知触发条件
当检测到以下负面情绪时，系统会自动发送邮件通知：
- 哭闹、哭泣
- 生气、不安
- 痛苦、烦躁
- 其他负面情绪

#### 6. 邮件内容示例
```
主题：👶 婴儿情绪异常警报 - 哭闹

检测类型: 视频检测
表情: 哭闹
整体状态: 不开心
情绪强度: 8/10
检测时间: 2026-03-13 12:30:45

请及时查看宝宝情况。
```

## API接口

### 检测相关
- `POST /analyze` - 图片检测
- `POST /api/video/analyze` - 视频检测
- `POST /api/camera/start` - 开启摄像头监测
- `POST /api/camera/stop` - 停止摄像头监测
- `POST /api/camera/analyze` - 分析摄像头帧
- `GET /api/camera/status` - 获取摄像头状态

### 数据相关
- `GET /api/timeline` - 获取时间线记录
- `GET /api/timeline/summary` - 获取时间线统计
- `GET /api/timeline/trends` - 获取情绪趋势
- `POST /api/timeline/export` - 导出时间线记录
- `POST /api/timeline/delete` - 删除时间线记录
- `GET /api/history` - 获取历史记录
- `GET /api/history/summary` - 获取历史统计
- `POST /api/history/export` - 导出历史记录
- `POST /api/history/delete` - 删除历史记录

### 邮件通知相关
- `POST /api/email/test` - 测试邮件配置
- `GET /api/email/status` - 获取邮件服务状态

### 检测状态相关
- `GET /api/detection/status` - 获取检测状态
- `POST /api/detection/stop` - 停止当前检测

## 注意事项

1. **检测互斥**：图片检测、视频检测和摄像头监测不能同时进行
2. **通知规则**：只有视频检测和摄像头检测的负面情绪才会发送邮件通知
3. **摄像头权限**：使用摄像头监测需要浏览器授权
4. **网络要求**：需要稳定的网络连接以调用API
5. **隐私保护**：所有图像数据仅用于分析，不会存储或分享
6. **邮件授权码**：SMTP_PASSWORD是授权码，不是邮箱密码

## 故障排除

### 摄像头无法访问
- 检查浏览器权限设置
- 确保使用HTTPS或localhost
- 尝试使用不同的浏览器

### 邮件发送失败
- 检查SMTP服务器地址和端口是否正确
- 确认使用的是授权码而非邮箱密码
- 检查发件人邮箱是否开启了SMTP服务
- 查看后端日志获取详细错误信息

### 检测失败
- 检查API密钥是否正确
- 确认网络连接正常
- 查看后端日志获取详细错误信息

### 端口被占用
- 修改 `.env` 中的 `APP_PORT` 为其他端口
- 或关闭占用端口的程序

## 开发计划

- [ ] 添加用户认证系统
- [ ] 支持多婴儿监测
- [ ] 添加数据分析报告
- [ ] 添加语音提醒功能
- [ ] 支持微信/钉钉通知

## 许可证

MIT License
