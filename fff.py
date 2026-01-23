import requests

url = "https://filebin.net/upload"
files = {"file": open("/Users/smartrui/Downloads/WX20260113-183416@2x.png", "rb")}
response = requests.post(url, files=files)

print(response.json())