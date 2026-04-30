# 短视频脚本生成器 Web 服务

基于 Flask 的短视频脚本生成器 Web 界面，方便团队共享使用。

## 🚀 快速启动

```bash
# 1. 进入项目目录
cd script_generator

# 2. 安装依赖（如果需要）
pip install flask requests

# 3. 启动服务
python app.py

# 4. 打开浏览器访问
# http://localhost:5000
```

## 📋 功能特性

### 页面1：首页
- 显示所有可用产品列表
- 查看最近生成的历史记录
- 使用流程说明

### 页面2：脚本生成页面
- **Step 1** - 选择产品
- **Step 2** - 输入原始文案（可使用默认文案或自定义）
- **Step 3** - 生成10个版本方向（人群/场景/情绪/钩子）
- **Step 4** - 选择版本（支持多选、自定义添加）
- **Step 5** - 选择活动模板
- **Step 6** - 异步生成脚本（显示进度）
- **Step 7** - 查看结果（脚本、校验、合规检查、评分）

### 页面3：历史记录
- 查看所有历史生成记录
- 查看详情
- 一键下载为 Markdown 文件
- 删除记录

## 📁 目录结构

```
script_generator/
├── app.py                    # Flask 主应用
├── templates/
│   ├── base.html             # 基础模板
│   ├── index.html            # 首页
│   ├── generate.html         # 生成页面
│   ├── history.html          # 历史记录
│   └── history_detail.html   # 历史详情
├── static/
│   ├── style.css             # 样式
│   └── script.js             # 前端脚本
├── workflow.py               # 主工作流（已有）
├── llm_provider.py           # LLM 供应商（已有）
├── skeleton_parser.py        # 骨架解析（已有）
├── validator.py              # 校验（已有）
├── compliance.py              # 合规检查（已有）
├── scoring.py                 # 评分（已有）
├── products/                  # 产品配置
│   ├── 7901_donlim_whole_house/
│   └── 7902_donlim_steam_glove/
└── history/                   # 生成历史记录
```

## 🔧 配置说明

### LLM 配置
默认使用火山引擎豆包模型，如果需要使用其他模型，可以设置环境变量：

```bash
# 火山引擎（默认）
export VOLC_API_KEY="your-api-key"

# 阿里云通义千问
export DASHSCOPE_API_KEY="your-api-key"

# OpenAI
export OPENAI_API_KEY="your-api-key"
export OPENAI_BASE_URL="https://api.openai.com/v1"
```

### 产品配置
在 `products/` 目录下，每个产品有独立的文件夹，包含：
- `config.py` - 产品配置
- `original_script.txt` - 默认原始文案
- `compliance_words.py` - 自定义违规词
- `activity_templates.py` - 活动模板
- `hooks_library.json` - 钩子库

## 🌐 API 接口

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/products` | GET | 获取产品列表 |
| `/api/products/<id>` | GET | 获取产品详情 |
| `/api/generate-versions` | POST | 生成版本方向 |
| `/api/generate-scripts` | POST | 生成脚本（异步） |
| `/api/task/<id>` | GET | 获取任务状态 |
| `/api/task/<id>/results` | GET | 获取任务结果 |
| `/api/history` | GET | 获取历史记录 |
| `/api/history/<id>` | GET/DELETE | 查看/删除记录 |
| `/api/download/<id>` | GET | 下载记录文件 |

## ⚠️ 注意事项

1. **网络要求**：需要能够访问 LLM 服务商 API
2. **生成时间**：脚本生成可能需要1-3分钟，请耐心等待
3. **并发限制**：建议一次选择不超过5个版本，避免超时
4. **历史记录**：生成记录保存在 `history/` 目录，定期清理可节省空间

## 🛠️ 故障排除

### 启动失败
```bash
# 检查 Flask 是否安装
pip show flask

# 如果没有安装
pip install flask
```

### LLM 调用失败
- 检查网络连接
- 确认 API Key 是否正确配置
- 查看控制台错误信息

### 页面样式异常
- 确认 `static/` 目录存在且有正确权限
- 清除浏览器缓存

## 📝 开发说明

### 添加新产品
1. 在 `products/` 下创建新目录
2. 复制 `config.py` 等配置文件
3. 修改 `workflow.py` 中的 `PRODUCT_DIR_TO_ID` 映射
4. 重启服务

### 自定义样式
- 修改 `static/style.css`
- 支持响应式布局，移动端友好

## 📄 许可证
内部使用
