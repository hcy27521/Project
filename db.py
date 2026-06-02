import os
import pymysql
from pymysql import cursors

# 从环境变量读取配置，如果没有则使用默认值（方便本地直接运行）
DB_CONFIG = {
    'host': os.environ.get('MYSQL_HOST', 'localhost'),
    'user': os.environ.get('MYSQL_USER', 'root'),
    'password': os.environ.get('MYSQL_PASSWORD', 'wu200497327'),  # 默认密码保持不变
    'database': os.environ.get('MYSQL_DATABASE', 'cloud_db'),
    'charset': 'utf8mb4',
    'cursorclass': cursors.DictCursor
}

def get_db_connection():
    return pymysql.connect(**DB_CONFIG)

def init_db():
    """初始化数据库：创建 users 表、tasks 表，并插入演示用户"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 创建 users 表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(50) UNIQUE NOT NULL,
            password VARCHAR(100) NOT NULL
        )
    ''')
    
    # 创建 tasks 表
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
    
    # 插入一个测试用户（如果不存在）
    cursor.execute("SELECT * FROM users WHERE username = 'test'")
    if not cursor.fetchone():
        cursor.execute("INSERT INTO users (username, password) VALUES ('test', '123')")
    
    conn.commit()
    cursor.close()
    conn.close()
    print("数据库初始化完成（users, tasks 表已就绪）")