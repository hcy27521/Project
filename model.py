# model.py
import os
from openai import OpenAI

# 初始化客户端（请将下面的 API Key 替换为你自己的）
client = OpenAI(
    api_key="sk-cbd4fcb41ac14939ab42169a3e76e101",  # 替换为真实 Key
    base_url="https://api.deepseek.com/v1"
)

def call_deepseek(prompt):
    """调用 DeepSeek 模型，返回回答"""
    try:
        response = client.chat.completions.create(
            model="deepseek-chat",  # 或者 deepseek-coder
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=200
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"模型调用出错：{str(e)}"

# 为了保持和原接口一致，可以定义 predict 函数
def predict(user_input):
    """用户输入任意文本，模型返回分析结果"""
    return call_deepseek(user_input)