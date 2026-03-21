"""
视频编码转换脚本
将无法播放的视频转换为H.264编码格式
"""
from moviepy import VideoFileClip
import os
import glob

# 需要转换的视频列表
videos_to_convert = [
    "A1-蓝瓜子斑（细斑石斑鱼）沉底擦底游动异常视频.mp4",
    "A2-蓝瓜子斑（细斑石斑鱼）吃饱后视频.mp4",
    "A3-蓝瓜子斑（细斑石斑鱼）水面正常游动视频.mp4",
    "A4-蓝瓜子斑（细斑石斑鱼）水上平常游动视频.mp4",
    "A6-1-蓝瓜子斑（细斑石斑鱼）异常不吃料视频.mp4"
]

print("开始视频编码转换...")
print("=" * 60)

for video_file in videos_to_convert:
    if not os.path.exists(video_file):
        print(f"❌ 文件不存在: {video_file}")
        continue
    
    # 生成输出文件名
    output_file = video_file.replace('.mp4', '_converted.mp4')
    
    print(f"\n正在转换: {video_file}")
    print(f"输出文件: {output_file}")
    
    try:
        # 加载视频
        clip = VideoFileClip(video_file)
        
        # 转换为H.264编码 (libx264)
        # audio_codec='aac' 确保音频也使用兼容的编码
        clip.write_videofile(
            output_file,
            codec='libx264',
            audio_codec='aac'
        )
        
        clip.close()
        
        # 获取文件大小
        original_size = os.path.getsize(video_file) / (1024 * 1024)
        converted_size = os.path.getsize(output_file) / (1024 * 1024)
        
        print(f"✅ 转换成功!")
        print(f"   原文件大小: {original_size:.2f} MB")
        print(f"   转换后大小: {converted_size:.2f} MB")
        
        # 备份原文件，用转换后的文件替换
        backup_file = video_file + '.backup'
        os.rename(video_file, backup_file)
        os.rename(output_file, video_file)
        print(f"   已备份原文件到: {backup_file}")
        print(f"   已用转换后的文件替换原文件")
        
    except Exception as e:
        print(f"❌ 转换失败: {e}")
        import traceback
        traceback.print_exc()
        # 清理临时文件
        if os.path.exists(output_file):
            os.remove(output_file)

print("\n" + "=" * 60)
print("视频转换完成!")
print("\n说明:")
print("- 转换后的视频使用H.264编码，兼容所有主流浏览器")
print("- 原文件已备份为 .backup 后缀")
print("- 如果转换后的视频播放正常，可以手动删除 .backup 文件")
