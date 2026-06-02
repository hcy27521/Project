from flask import Flask, request, jsonify, render_template, session
from flask_cors import CORS
from db import get_db_connection, init_db
from model import predict  # 模型调用函数，假设你的 model.py 已实现 DeepSeek 调用

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-in-production'
CORS(app)

# 初始化数据库（建表 + 测试用户）
init_db()

# 登录页面
@app.route('/')
def login_page():
    return render_template('login.html')

# 登录接口
@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE username = %s AND password = %s", (username, password))
    user = cursor.fetchone()
    cursor.close()
    conn.close()
    if user:
        session['user_id'] = user['id']
        session['username'] = user['username']
        return jsonify({'code': 200, 'message': 'success'})
    else:
        return jsonify({'code': 401, 'message': '用户名或密码错误'})

# 主页（任务看板）
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return render_template('login.html')
    return render_template('dashboard.html', username=session.get('username', ''))

# ---------- 任务管理 API ----------
# 获取当前用户的所有任务
@app.route('/api/tasks')
def get_tasks():
    if 'user_id' not in session:
        return jsonify({'code': 401, 'message': '未登录'})
    user_id = session['user_id']
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM tasks WHERE user_id = %s ORDER BY due_date", (user_id,))
    tasks = cursor.fetchall()
    cursor.close()
    conn.close()
    
    # 将 due_date 从 datetime 对象转为 YYYY-MM-DD 字符串
    for task in tasks:
        if task['due_date']:
            # task['due_date'] 可能是 datetime.date 或 datetime.datetime 对象
            task['due_date'] = task['due_date'].strftime('%Y-%m-%d')
    
    return jsonify({'code': 200, 'data': tasks})

# 添加任务
@app.route('/api/tasks', methods=['POST'])
def add_task():
    if 'user_id' not in session:
        return jsonify({'code': 401, 'message': '未登录'})
    data = request.get_json()
    user_id = session['user_id']
    task_name = data.get('task_name')
    subtask = data.get('subtask', '')
    due_date = data.get('due_date')
    status = data.get('status', '未开始')
    priority = data.get('priority', '中')
    if not task_name or not due_date:
        return jsonify({'code': 400, 'message': '任务名称和截止日期不能为空'})
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO tasks (user_id, task_name, subtask, due_date, status, priority) VALUES (%s, %s, %s, %s, %s, %s)",
        (user_id, task_name, subtask, due_date, status, priority)
    )
    conn.commit()
    new_id = cursor.lastrowid
    cursor.close()
    conn.close()
    return jsonify({'code': 200, 'message': '添加成功', 'id': new_id})

# 更新任务
@app.route('/api/tasks/<int:task_id>', methods=['PUT'])
def update_task(task_id):
    if 'user_id' not in session:
        return jsonify({'code': 401, 'message': '未登录'})
    data = request.get_json()
    conn = get_db_connection()
    cursor = conn.cursor()
    # 先检查任务是否属于当前用户
    cursor.execute("SELECT * FROM tasks WHERE id = %s AND user_id = %s", (task_id, session['user_id']))
    if not cursor.fetchone():
        cursor.close()
        conn.close()
        return jsonify({'code': 403, 'message': '无权操作'})
    # 更新字段
    task_name = data.get('task_name')
    subtask = data.get('subtask')
    due_date = data.get('due_date')
    status = data.get('status')
    priority = data.get('priority')
    cursor.execute(
        "UPDATE tasks SET task_name=%s, subtask=%s, due_date=%s, status=%s, priority=%s WHERE id=%s",
        (task_name, subtask, due_date, status, priority, task_id)
    )
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({'code': 200, 'message': '更新成功'})

# 删除任务
@app.route('/api/tasks/<int:task_id>', methods=['DELETE'])
def delete_task(task_id):
    if 'user_id' not in session:
        return jsonify({'code': 401, 'message': '未登录'})
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM tasks WHERE id = %s AND user_id = %s", (task_id, session['user_id']))
    conn.commit()
    affected = cursor.rowcount
    cursor.close()
    conn.close()
    if affected:
        return jsonify({'code': 200, 'message': '删除成功'})
    else:
        return jsonify({'code': 404, 'message': '任务不存在'})

# ---------- 模型调用接口（智能任务助手）----------
@app.route('/api/predict', methods=['POST'])
def predict_api():
    if 'user_id' not in session:
        return jsonify({'code': 401, 'message': '未登录'})
    
    data = request.get_json()
    user_input = data.get('input', '')
    if not user_input:
        return jsonify({'code': 400, 'message': '请输入问题'})
    
    # 1. 获取当前用户的所有未完成任务（未完成包括：未开始、进行中）
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT task_name, subtask, due_date, priority, status 
        FROM tasks 
        WHERE user_id = %s AND status != '已完成'
        ORDER BY due_date
    """, (session['user_id'],))
    tasks = cursor.fetchall()
    cursor.close()
    conn.close()
    
    # 2. 构建任务列表文本
    if tasks:
        task_desc = "当前用户未完成的任务如下：\n"
        for idx, t in enumerate(tasks, 1):
            task_desc += f"{idx}. {t['task_name']} | 子任务：{t['subtask'] or '无'} | 截止：{t['due_date']} | 优先级：{t['priority']} | 状态：{t['status']}\n"
    else:
        task_desc = "当前用户没有未完成的任务。\n"
    
    # 3. 组合完整提示词
    full_prompt = f"{task_desc}\n用户问题：{user_input}\n请根据上面的任务信息，直接回答用户的问题（要具体、有帮助）。"
    
    # 4. 调用模型（假设你的 model.predict 函数接收一个字符串 prompt）
    result = predict(full_prompt)
    
    return jsonify({'code': 200, 'result': result})

if __name__ == '__main__':
    app.run(host='0.0.0.0', debug=True, port=5000)