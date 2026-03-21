"""
石斑鱼养殖病害防控智能体 - Web应用
"""

from flask import Flask, render_template, jsonify, request, send_from_directory, Response
import pandas as pd
import os
import re
from disease_agent import FishDiseaseAgent, format_report

app = Flask(__name__)

# 全局智能体实例
agent = FishDiseaseAgent()

# 数据文件路径
DATA_FILE = "DataWater.xlsx"
VIDEO_DIR = "."


def load_water_data():
    """加载水质数据"""
    try:
        df = pd.read_excel(DATA_FILE)
        # 将DataFrame转换为字典列表
        data = df.to_dict('records')
        return data
    except Exception as e:
        print(f"加载数据失败: {e}")
        return []


def get_video_files():
    """获取视频文件列表"""
    video_extensions = ['.mp4', '.avi', '.mov', '.mkv']
    videos = []
    try:
        for file in os.listdir(VIDEO_DIR):
            if any(file.lower().endswith(ext) for ext in video_extensions):
                videos.append(file)
    except Exception as e:
        print(f"获取视频文件失败: {e}")
    return videos


@app.route('/')
def index():
    """主页"""
    return render_template('index.html')


@app.route('/api/pools')
def get_pools():
    """获取所有池号列表"""
    data = load_water_data()
    pools = []
    for row in data:
        system = row.get('系统', '')
        building = row.get('池号', '')
        # 使用系统列作为池号（如A1, A2, B1等），过滤掉无效数据
        if system and str(system) not in ['nan', '/', '-', ''] and pd.notna(system):
            pools.append({
                'id': str(system),
                'system': str(building) if pd.notna(building) else ''
            })
    return jsonify(pools)


@app.route('/api/diagnose/<pool_id>')
def diagnose_pool(pool_id):
    """对指定池进行诊断"""
    # 加载数据
    data = load_water_data()
    
    # 找到对应池的数据（使用系统列匹配）
    pool_data = None
    for row in data:
        if str(row.get('系统', '')) == pool_id:
            pool_data = row
            break
    
    if not pool_data:
        return jsonify({'error': '未找到该池的数据'}), 404
    
    # 获取视频文件
    videos = get_video_files()
    
    # 执行诊断
    report = agent.diagnose(pool_data, videos)
    
    # 构建响应
    response = {
        'pool_id': report.pool_id,
        'overall_risk': report.overall_risk.value,
        'summary': report.summary,
        'water_quality': [
            {
                'parameter': r.parameter,
                'value': r.value,
                'unit': r.unit,
                'status': r.status,
                'message': r.message,
                'suggestion': r.suggestion
            }
            for r in report.water_quality_results
        ],
        'behaviors': [
            {
                'type': r.behavior_type.value,
                'detected': r.detected,
                'confidence': r.confidence,
                'description': r.description,
                'possible_causes': r.possible_causes,
                'suggestions': r.suggestions
            }
            for r in report.behavior_results if r.detected
        ],
        'diseases': [
            {
                'name': p.disease_name,
                'risk_level': p.risk_level.value,
                'probability': p.probability,
                'symptoms': p.symptoms,
                'emergency_actions': p.emergency_actions,
                'prevention_measures': p.prevention_measures
            }
            for p in report.disease_predictions
        ],
        'recommendations': report.recommendations,
        'text_report': format_report(report)
    }
    
    return jsonify(response)


@app.route('/api/diagnose_all')
def diagnose_all():
    """对所有池进行诊断"""
    data = load_water_data()
    videos = get_video_files()
    
    results = []
    for row in data:
        system_id = row.get('系统', '')
        # 使用系统列作为池号，过滤掉无效数据
        if system_id and str(system_id) not in ['nan', '/', '-', ''] and pd.notna(system_id):
            try:
                report = agent.diagnose(row, videos)
                
                # 判断水质是否异常
                water_abnormal = any(r.status in ['警告', '危险'] for r in report.water_quality_results)
                
                # 判断视频是否异常（根据池号匹配视频文件名）
                # 定义有视频的池列表（A1-A6-4有视频，其他池无视频输入算异常）
                pools_with_video = ['A1', 'A2', 'A3', 'A4', 'A5', 'A6-1', 'A6-2', 'A6-3', 'A6-4']
                
                # 定义视频正常的池（A2-A5的视频是正常的）
                pools_with_normal_video = ['A2', 'A3', 'A4', 'A5']
                
                if str(system_id) in pools_with_normal_video:
                    # A2-A5的视频是正常的，没有异常
                    video_abnormal = False
                elif str(system_id) in pools_with_video:
                    # 其他有视频的池，根据视频内容判断
                    pool_videos = [v for v in videos if str(system_id) in v or 
                                  (str(system_id).startswith('A') and '蓝瓜子斑' in v) or
                                  (str(system_id).startswith('E') and '青斑' in v)]
                    video_abnormal = False
                    for v in pool_videos:
                        if any(keyword in v for keyword in ['擦底', '沉底', '离群', '独游', '靠壁', '贴壁', '异常', '不吃料']):
                            video_abnormal = True
                            break
                else:
                    # A6-4之后的池无视频输入，算视频异常
                    video_abnormal = True
                
                # 根据新标准确定颜色
                # 红色：水质和视频都有异常
                # 黄色：水质异常，视频正常
                # 橙色：水质正常，视频异常
                # 绿色：都正常
                if water_abnormal and video_abnormal:
                    color_status = 'red'  # 红色
                elif water_abnormal and not video_abnormal:
                    color_status = 'yellow'  # 黄色
                elif not water_abnormal and video_abnormal:
                    color_status = 'orange'  # 橙色
                else:
                    color_status = 'green'  # 绿色/正常
                
                results.append({
                    'pool_id': str(system_id),  # 使用系统列作为显示ID
                    'overall_risk': report.overall_risk.value,
                    'summary': report.summary,
                    'abnormal_count': len([r for r in report.water_quality_results if r.status != '正常']),
                    'water_abnormal': water_abnormal,
                    'video_abnormal': video_abnormal,
                    'color_status': color_status
                })
            except Exception as e:
                print(f"诊断池 {system_id} 时出错: {e}")
    
    return jsonify(results)


@app.route('/api/videos')
def get_videos():
    """获取视频文件信息"""
    videos = get_video_files()
    video_info = []
    
    for video in videos:
        # 从文件名分析行为
        behaviors = []
        if '擦底' in video or '沉底' in video:
            behaviors.append('擦底游动')
        if '离群' in video or '独游' in video:
            behaviors.append('离群游动')
        if '靠壁' in video or '贴壁' in video:
            behaviors.append('靠壁游动')
        
        video_info.append({
            'filename': video,
            'detected_behaviors': behaviors if behaviors else ['未识别异常']
        })
    
    return jsonify(video_info)


@app.route('/api/pool_raw_data/<pool_id>')
def get_pool_raw_data(pool_id):
    """获取指定池的原始水质数据"""
    data = load_water_data()
    
    # 找到对应池的数据（使用系统列匹配）
    for row in data:
        if str(row.get('系统', '')) == pool_id:
            # 清理数据，处理NaN值
            clean_data = {}
            for key, value in row.items():
                if pd.notna(value):
                    clean_data[key] = value
                else:
                    clean_data[key] = '-'
            return jsonify(clean_data)
    
    return jsonify({'error': '未找到该池的数据'}), 404


@app.route('/A1')
def a1_analysis():
    """A1池详细分析页面"""
    return app.send_static_file('A1_analysis.html')


@app.route('/video/<path:filename>')
def serve_video(filename):
    """提供视频文件服务 - 支持Range请求用于视频流"""
    try:
        file_path = os.path.join('.', filename)
        if not os.path.exists(file_path):
            return jsonify({'error': '视频文件不存在'}), 404
        
        file_size = os.path.getsize(file_path)
        
        # 处理Range请求
        range_header = request.headers.get('Range', None)
        if range_header:
            # 解析Range头，例如: bytes=0-1023
            match = re.match(r'bytes=(\d+)-(\d*)', range_header)
            if match:
                start = int(match.group(1))
                end = int(match.group(2)) if match.group(2) else file_size - 1
                
                # 确保end不超过文件大小
                end = min(end, file_size - 1)
                
                # 读取指定范围的数据
                with open(file_path, 'rb') as f:
                    f.seek(start)
                    data = f.read(end - start + 1)
                
                response = Response(data, 206, mimetype='video/mp4')
                response.headers.add('Content-Range', f'bytes {start}-{end}/{file_size}')
                response.headers.add('Accept-Ranges', 'bytes')
                response.headers.add('Content-Length', str(len(data)))
                return response
        
        # 非Range请求，返回整个文件
        response = send_from_directory('.', filename)
        response.headers.add('Accept-Ranges', 'bytes')
        response.headers.add('Content-Length', str(file_size))
        return response
        
    except Exception as e:
        print(f"视频服务错误: {e}")
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
