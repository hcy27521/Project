# 使用官方 Python 镜像作为基础
FROM python:3.9-slim

# 设置工作目录
WORKDIR /app

# 复制依赖文件并安装
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制所有项目代码
COPY . .

# 暴露端口（Flask 默认 5000）
EXPOSE 5000

# 启动命令
CMD ["python", "app.py"]