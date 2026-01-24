import requests
import random
import string
import os
import time
from urllib.parse import quote

def generate_random_string(length=8):
    """生成指定长度的随机字母数字字符串"""
    chars = string.ascii_letters + string.digits
    return ''.join(random.choice(chars) for _ in range(length))

def upload_file_to_filebin(file_path, custom_bin_id=None):
    if not os.path.exists(file_path):
        print(f"❌ 错误: 找不到文件 {file_path}")
        return

    # 1. 确定 Bin ID
    # 如果没指定，就随机生成一个 (注意：频繁生成新 ID 容易被限流)
    if custom_bin_id:
        bin_id = custom_bin_id
    else:
        bin_id = generate_random_string(8)
        
    cid = generate_random_string(8)
    filename = os.path.basename(file_path)
    encoded_filename = quote(filename)

    base_url = "https://filebin.net"
    url = f"{base_url}/{bin_id}/{encoded_filename}"

    # 2. 设置 User-Agent 和其他 Header
    # 这里模拟一个标准的 Chrome 浏览器
    user_agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

    headers = {
        'accept': 'application/json',
        'cid': cid,
        'Content-Type': 'application/octet-stream',
        'User-Agent': user_agent  # <--- 新增在这里
    }

    print(f"准备上传: {filename}")
    print(f"目标 URL: {url}")
    print(f"使用的 User-Agent: {user_agent[:50]}...") # 打印一部分看看
    
    # 3. 重试逻辑
    max_retries = 3
    for attempt in range(max_retries + 1):
        try:
            with open(file_path, 'rb') as f:
                # 发送 POST 请求
                response = requests.post(url, headers=headers, data=f)

            # 成功
            if response.status_code == 201:
                print("\n✅ 上传成功!")
                result = response.json()
                # 打印完整返回信息
                import json
                print(json.dumps(result, indent=2, ensure_ascii=False))
                print(f"\n📂 查看链接: https://filebin.net/{bin_id}")
                return result

            # 限流处理 (429)
            elif response.status_code == 429:
                print(f"\n⚠️  触发限流 (Attempt {attempt + 1}/{max_retries + 1})")
                if attempt < max_retries:
                    wait_seconds = int(response.headers.get("Retry-After", 10))
                    print(f"⏳ 等待 {wait_seconds} 秒后重试...")
                    time.sleep(wait_seconds)
                    continue
                else:
                    print("❌ 重试次数耗尽。")
                    return None

            # 其他错误
            else:
                print(f"❌ 上传失败. HTTP {response.status_code}")
                print("响应内容:", response.text)
                return None

        except Exception as e:
            print(f"❌ 发生异常: {e}")
            return None

if __name__ == "__main__":
    # 创建测试文件
    target_file = "/Users/smartrui/Downloads/智能体抖音文案.xlsx"
    if not os.path.exists(target_file):
        with open(target_file, "wb") as f:
            f.write(b"User Agent Test Content " * 50)

    # 建议指定一个固定的 bin id 进行测试，防止被封 IP
    # 随便写一个你喜欢的字符串即可
   # my_test_bin_id = "test_user_agent_001"
    
    upload_file_to_filebin(target_file)