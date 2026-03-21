# 石斑鱼养殖病害防控智能体

基于本体的水质监测与行为分析系统，用于石斑鱼养殖病害的智能预防与诊断。

## 功能特点

- 🐟 多鱼池实时监测（A1-A6）
- 📊 水质数据可视化分析
- 🎥 视频行为异常检测
- 🧠 基于本体的智能诊断
- 💡 综合防控建议生成

## 技术栈

- **后端**: Flask + Python
- **前端**: HTML5 + CSS3 + JavaScript
- **数据**: Pandas + RDFLib (本体库)
- **部署**: Render / GitHub Pages

## 在线访问

🌐 **公网地址**: https://your-app-name.onrender.com

## 本地运行

```bash
# 安装依赖
pip install -r requirements.txt

# 运行应用
python app.py
```

访问 http://localhost:5000

## 项目结构

```
.
├── app.py                 # Flask主应用
├── disease_agent.py       # 病害诊断智能体
├── fish_disease_ontology.ttl  # 本体库定义
├── DataWater.xlsx         # 水质数据
├── requirements.txt       # Python依赖
├── templates/
│   └── index.html        # 主页面
└── static/               # 静态资源
```

## 视频数据

项目包含以下石斑鱼行为视频：
- A1: 沉底擦底游动异常
- A2: 吃饱后状态
- A3: 水面正常游动
- A4: 水上平常游动
- A5: 水下正常游动
- A6-1: 异常不吃料
- A6-2: 正常抢食
- A6-3: 水下靠壁游动异常
- A6-4: 异常离群

## 许可证

MIT License
