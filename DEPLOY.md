# 部署指南

## 部署到 Render (推荐)

### 1. 创建 GitHub 仓库

1. 访问 https://github.com/new
2. 创建新仓库，命名为 `fish-disease-prevention`
3. 按照提示将本地代码推送到GitHub

```bash
# 在本地项目目录执行
git remote remove origin
git remote add origin https://github.com/你的用户名/fish-disease-prevention.git
git branch -M main
git push -u origin main
```

### 2. 上传视频文件

由于视频文件较大（约300MB），建议：

**方案A: 使用 Git LFS (推荐)**
```bash
# 安装 Git LFS
git lfs install

# 追踪视频文件
git lfs track "*.mp4"
git add .gitattributes

# 添加视频文件并提交
git add *.mp4
git commit -m "Add video files"
git push
```

**方案B: 手动上传到 Render**
- 在Render部署后，通过SSH或文件管理器上传视频文件到项目根目录

**方案C: 使用云存储**
- 将视频上传到阿里云OSS、AWS S3等云存储
- 修改代码中的视频路径指向云存储URL

### 3. 部署到 Render

1. 访问 https://render.com 并注册/登录
2. 点击 "New +" → "Web Service"
3. 连接你的 GitHub 仓库
4. 配置部署参数：
   - **Name**: fish-disease-prevention
   - **Environment**: Python 3
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn app:app`
   - **Plan**: Free

5. 点击 "Create Web Service"

6. 等待部署完成，Render会提供一个公网URL，例如：
   `https://fish-disease-prevention.onrender.com`

### 4. 环境变量配置 (可选)

如果需要在Render上设置环境变量：
1. 在Render Dashboard中找到你的服务
2. 点击 "Environment" 标签
3. 添加必要的环境变量

### 5. 验证部署

访问Render提供的URL，确认：
- ✅ 首页正常加载
- ✅ 水质数据显示正常
- ✅ 视频可以播放
- ✅ 智能诊断功能正常

## 备选部署方案

### 部署到 PythonAnywhere

1. 注册 https://www.pythonanywhere.com
2. 上传代码文件
3. 创建虚拟环境并安装依赖
4. 配置WSGI文件
5. 启动服务

### 部署到 Heroku

```bash
# 安装 Heroku CLI
# 登录
heroku login

# 创建应用
heroku create fish-disease-prevention

# 推送代码
git push heroku main

# 打开应用
heroku open
```

## 注意事项

1. **视频文件**: 视频文件较大，首次部署可能需要较长时间
2. **免费额度**: Render免费版有每月750小时的运行时间限制
3. **休眠机制**: 免费版15分钟无访问会休眠，首次访问可能需要等待几秒唤醒
4. **存储**: 免费版有512MB存储空间，视频文件总大小约300MB，在限制范围内

## 故障排除

### 视频无法播放
- 检查视频文件是否正确上传到服务器
- 确认视频编码为H.264格式
- 查看浏览器控制台错误信息

### 应用无法启动
- 检查Render日志: Dashboard → Logs
- 确认requirements.txt中的依赖正确安装
- 检查Procfile配置是否正确

### 内存不足
- Render免费版有512MB内存限制
- 如果超出，考虑升级套餐或优化代码
