"""
启动脚本 - 下载视频文件并启动应用
"""
import os
import requests
import time

RELEASE_BASE_URL = "https://github.com/sddxl150-star/fish-disease-prevention/releases/download/v1.0.0"

VIDEO_FILES = {
    "A1-.mp4": "A1-蓝瓜子斑（细斑石斑鱼）沉底擦底游动异常视频.mp4",
    "A2-.mp4": "A2-蓝瓜子斑（细斑石斑鱼）吃饱后视频.mp4",
    "A3-.mp4": "A3-蓝瓜子斑（细斑石斑鱼）水面正常游动视频.mp4",
    "A4-.mp4": "A4-蓝瓜子斑（细斑石斑鱼）水上平常游动视频.mp4",
    "A5-.mp4": "A5-蓝瓜子斑（细斑石斑鱼）水下正常游动视频.mp4",
    "A6-1-.mp4": "A6-1-蓝瓜子斑（细斑石斑鱼）异常不吃料视频.mp4",
    "A6-2-.mp4": "A6-2-蓝瓜子斑（细斑石斑鱼）正常抢食视频.mp4",
    "A6-3-.mp4": "A6-3-青斑（棕点石斑鱼）水下靠壁游动异常视频.mp4",
    "A6-4-.mp4": "A6-4-青斑（棕点石斑鱼）异常离群视频.mp4",
}


def download_videos():
    """下载视频文件"""
    print("开始下载视频文件...")
    
    for remote_name, local_name in VIDEO_FILES.items():
        if os.path.exists(local_name):
            print(f"视频文件已存在: {local_name}")
            continue
        
        url = f"{RELEASE_BASE_URL}/{remote_name}"
        print(f"下载: {url}")
        
        try:
            response = requests.get(url, stream=True, timeout=300)
            if response.status_code == 200:
                total_size = int(response.headers.get('content-length', 0))
                downloaded = 0
                
                with open(local_name, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)
                            downloaded += len(chunk)
                            if total_size > 0:
                                progress = (downloaded / total_size) * 100
                                print(f"\r下载进度: {progress:.1f}%", end="")
                
                print(f"\n完成: {local_name}")
            else:
                print(f"下载失败: {response.status_code}")
        except Exception as e:
            print(f"下载错误: {e}")
    
    print("视频下载完成!")


if __name__ == "__main__":
    download_videos()
    
    from app import app
    
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
