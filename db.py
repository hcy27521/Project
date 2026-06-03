import os
import pymysql
from pymysql import cursors
from urllib.parse import urlparse

def get_db_config():
    # 优先使用 Railway 提供的 DATABASE_URL
    database_url = os.environ.get('DATABASE_URL')
    if database_url:
        # 解析 mysql://user:password@host:port/database
        parsed = urlparse(database_url)
        return {
            'host': parsed.hostname,
            'user': parsed.username,
            'password': parsed.password,
            'database': parsed.path.lstrip('/'),
            'port': parsed.port or 3306,
            'charset': 'utf8mb4',
            'cursorclass': cursors.DictCursor
        }
    else:
        # 兼容本地开发或手动设置
        return {
            'host': os.environ.get('MYSQL_HOST', 'localhost'),
            'user': os.environ.get('MYSQL_USER', 'root'),
            'password': os.environ.get('MYSQL_PASSWORD', 'wu200497327'),
            'database': os.environ.get('MYSQL_DATABASE', 'cloud_db'),
            'charset': 'utf8mb4',
            'cursorclass': cursors.DictCursor
        }

DB_CONFIG = get_db_config()

def get_db_connection():
    return pymysql.connect(**DB_CONFIG)

def init_db():
    # 保持原有 init_db 逻辑不变
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(50) UNIQUE NOT NULL,
            password VARCHAR(100) NOT NULL
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS tasks (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL,
            task_name VARCHAR(200) NOT NULL,
            subtask TEXT,
            due_date DATE NOT NULL,
            status ENUM('未开始', '进行中', '已完成') DEFAULT '未开始',
            priority ENUM('低', '中', '高') DEFAULT '中',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    ''')
    
    cursor.execute("SELECT * FROM users WHERE username = 'test'")
    if not cursor.fetchone():
        cursor.execute("INSERT INTO users (username, password) VALUES ('test', '123')")
    
    conn.commit()
    cursor.close()
    conn.close()
    print("数据库初始化完成")