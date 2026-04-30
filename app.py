# -*- coding: utf-8 -*-
"""
短视频脚本生成器 Web 服务
Flask 应用主入口
"""

import os
import sys
import json
import uuid
import threading
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from functools import wraps

from flask import Flask, render_template, request, jsonify, send_file, Response
import importlib.util

# 添加当前目录到路径
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

from workflow import ProductManager, ScriptGenerator, HISTORY_DIR
from llm_provider import LLMProvider
from skeleton_parser import SkeletonParser
from validator import ScriptValidator
from compliance import ComplianceChecker
from scoring import HookScorer

# ==================== 全局配置 ====================
DEFAULT_API_URL = "https://ark.cn-beijing.volces.com/api/v3/chat/completions"
DEFAULT_API_KEY = "ark-b39db1ec-5b30-4bca-ac06-d12d4e92bef6-6fe67"
DEFAULT_MODEL_NAME = "doubao-seed-2-0-pro-260215"

# 生成配置
GENERATE_COUNT = 10
MAX_WORKERS = 3
REQUEST_INTERVAL = 2

# 产品目录映射
PRODUCT_DIR_TO_ID = {
    "7901_donlim_whole_house": "7901",
    "7902_donlim_steam_glove": "7902",
}

# ==================== Flask 应用 ====================
app = Flask(__name__)
app.config['SECRET_KEY'] = 'script-generator-secret-key-2024'
app.config['JSON_AS_ASCII'] = False

# 全局状态存储（用于异步任务跟踪）
generation_tasks = {}


def get_product_manager():
    """获取产品管理器实例"""
    return ProductManager()


def get_llm_provider():
    """获取 LLM 提供商（llm_provider.py 已内置默认配置，直接使用即可）"""
    return LLMProvider()


# ==================== 页面路由 ====================

@app.route('/')
def index():
    """首页"""
    pm = get_product_manager()
    products = pm.list_products()
    
    # 加载产品详细信息
    product_list = []
    for pid, name in products:
        try:
            config = pm.get_product_config(pid)
            product_list.append({
                "id": pid,
                "name": name,
                "description": getattr(config, 'PRODUCT_NAMES', [name])[0],
                "audiences": getattr(config, 'TARGET_AUDIENCES', [])[:3]
            })
        except:
            product_list.append({
                "id": pid,
                "name": name,
                "description": name,
                "audiences": []
            })
    
    # 获取最近的历史记录
    recent_history = get_recent_history(5)
    
    return render_template('index.html', 
                           products=product_list,
                           recent_history=recent_history)


@app.route('/generate')
@app.route('/generate/<product_id>')
def generate_page(product_id=None):
    """脚本生成页面"""
    pm = get_product_manager()
    products = pm.list_products()
    
    product_list = []
    for pid, name in products:
        product_list.append({
            "id": pid,
            "name": name
        })
    
    # 获取默认文案
    default_script = ""
    selected_product = None
    
    if product_id:
        try:
            config = pm.get_product_config(product_id)
            product_path = pm.get_product_path(product_id)
            script_path = os.path.join(product_path, "original_script.txt")
            if os.path.exists(script_path):
                with open(script_path, 'r', encoding='utf-8') as f:
                    default_script = f.read()
            selected_product = {
                "id": product_id,
                "name": getattr(config, 'PRODUCT_NAMES', [product_id])[0]
            }
        except Exception as e:
            print(f"加载产品失败: {e}")
    
    # 加载活动模板
    activity_templates = load_activity_templates()
    
    return render_template('generate.html',
                           products=product_list,
                           selected_product=selected_product,
                           default_script=default_script,
                           activity_templates=activity_templates)


@app.route('/history')
def history_page():
    """历史记录页面"""
    history_list = get_all_history()
    return render_template('history.html', history_list=history_list)


@app.route('/history/<run_id>')
def history_detail_page(run_id):
    """历史记录详情"""
    run_path = os.path.join(HISTORY_DIR, run_id)
    summary_path = os.path.join(run_path, "summary.json")
    
    if not os.path.exists(summary_path):
        return "记录不存在", 404
    
    with open(summary_path, 'r', encoding='utf-8') as f:
        summary = json.load(f)
    
    # 加载每个版本的详细信息
    versions = []
    for script_info in summary.get('scripts', []):
        version_title = script_info.get('title', '')
        version_num = version_title.split("｜")[0] if "｜" in version_title else version_title
        
        report_path = os.path.join(run_path, f"{version_num}_report.json")
        if os.path.exists(report_path):
            with open(report_path, 'r', encoding='utf-8') as f:
                report = json.load(f)
            versions.append({
                "title": version_title,
                "script": script_info.get('script', ''),
                "version_info": report.get('version', {}),
                "validation": report.get('validation', {}),
                "compliance": report.get('compliance', {}),
                "hook_score": report.get('hook_score', {}),
                "status": script_info.get('status', 'unknown')
            })
    
    return render_template('history_detail.html',
                           summary=summary,
                           versions=versions)


@app.route('/hooks')
@app.route('/hooks/<product_id>')
def hooks_page(product_id=None):
    """钩子库管理页面"""
    pm = get_product_manager()
    products = pm.list_products()
    
    product_list = []
    for pid, name in products:
        product_list.append({
            "id": pid,
            "name": name
        })
    
    selected_product = None
    hooks_library = []
    
    if product_id:
        try:
            config = pm.get_product_config(product_id)
            product_path = pm.get_product_path(product_id)
            selected_product = {
                "id": product_id,
                "name": getattr(config, 'PRODUCT_NAMES', [product_id])[0]
            }
            
            # 加载钩子库
            hooks_path = os.path.join(product_path, "hooks_library.json")
            if os.path.exists(hooks_path):
                with open(hooks_path, 'r', encoding='utf-8') as f:
                    hooks_library = json.load(f)
        except Exception as e:
            print(f"加载产品失败: {e}")
    
    return render_template('hooks.html',
                           products=product_list,
                           selected_product=selected_product,
                           hooks_library=hooks_library)


# ==================== API 路由 ====================

@app.route('/api/products')
def api_products():
    """获取产品列表"""
    pm = get_product_manager()
    products = pm.list_products()
    
    result = []
    for pid, name in products:
        try:
            config = pm.get_product_config(pid)
            result.append({
                "id": pid,
                "name": name,
                "description": getattr(config, 'PRODUCT_NAMES', [name])[0],
                "audiences": getattr(config, 'TARGET_AUDIENCES', []),
                "scenes": getattr(config, 'HIGH_FREQUENCY_SCENES', [])[:5]
            })
        except:
            result.append({
                "id": pid,
                "name": name,
                "description": name,
                "audiences": [],
                "scenes": []
            })
    
    return jsonify({"success": True, "data": result})


@app.route('/api/products/<product_id>')
def api_product_detail(product_id):
    """获取产品详情"""
    pm = get_product_manager()
    
    try:
        config = pm.get_product_config(product_id)
        product_path = pm.get_product_path(product_id)
        
        # 加载默认文案
        default_script = ""
        script_path = os.path.join(product_path, "original_script.txt")
        if os.path.exists(script_path):
            with open(script_path, 'r', encoding='utf-8') as f:
                default_script = f.read()
        
        # 加载活动模板
        activity_templates = load_activity_templates()
        
        # 加载用户偏好
        preferences = load_user_preferences(product_id)
        
        return jsonify({
            "success": True,
            "data": {
                "id": product_id,
                "name": getattr(config, 'PRODUCT_NAMES', [product_id])[0],
                "audiences": getattr(config, 'TARGET_AUDIENCES', []),
                "scenes": getattr(config, 'HIGH_FREQUENCY_SCENES', []),
                "pain_points": getattr(config, 'CORE_PAIN_POINTS', []),
                "selling_points": getattr(config, 'CORE_SELLING_POINTS', []),
                "default_script": default_script,
                "activity_templates": activity_templates,
                "preferences": preferences
            }
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 400


@app.route('/api/generate-versions', methods=['POST'])
def api_generate_versions():
    """生成版本方向列表"""
    data = request.get_json()
    product_id = data.get('product_id')
    original_script = data.get('original_script', '')
    
    if not product_id:
        return jsonify({"success": False, "error": "缺少产品ID"}), 400
    
    pm = get_product_manager()
    
    try:
        config = pm.get_product_config(product_id)
        product_path = pm.get_product_path(product_id)
        
        # 如果提供了自定义文案，写入临时文件
        if original_script:
            temp_script_path = os.path.join(product_path, "original_script_temp.txt")
            with open(temp_script_path, 'w', encoding='utf-8') as f:
                f.write(original_script)
            skeleton_parser = SkeletonParser(temp_script_path, product_id)
        else:
            script_path = os.path.join(product_path, "original_script.txt")
            skeleton_parser = SkeletonParser(script_path, product_id)
        
        # 解析骨架
        skeleton = skeleton_parser.parse()
        
        # 生成版本列表
        llm = get_llm_provider()
        
        target_audiences = getattr(config, "TARGET_AUDIENCES", [])
        high_freq_scenes = getattr(config, "HIGH_FREQUENCY_SCENES", [])
        
        # 加载用户偏好
        preferences = load_user_preferences(product_id)
        preference_context = ""
        if preferences:
            pref_parts = []
            if preferences.get('top_audiences'):
                pref_parts.append(f"用户偏好人群: {', '.join(preferences['top_audiences'][:3])}")
            if preferences.get('top_scenes'):
                pref_parts.append(f"用户偏好场景: {', '.join(preferences['top_scenes'][:3])}")
            if preferences.get('top_emotions'):
                pref_parts.append(f"用户偏好情绪: {', '.join(preferences['top_emotions'][:3])}")
            if pref_parts:
                preference_context = "\n\n【用户偏好信息】（优先推荐这些方向）：\n" + "\n".join(pref_parts)
        
        prompt = f"""你是顶级短视频编导，请按照以下要求生成{GENERATE_COUNT}个不同的短视频脚本版本参数。

要求：
1、每个版本必须包含：情绪变化、人群变化、场景变化、全新的前3秒钩子
2、严格避免重复表达，每个版本的情绪、人群、场景、钩子都不能重复
3、目标人群必须从以下列表中选择：{target_audiences}
4、场景必须从以下列表中选择或合理扩展：{high_freq_scenes}
5、情绪必须是短视频带货常用的情绪：怀旧、吐槽、焦虑、轻奢、气愤、科普、暖心、猎奇、崩溃、紧迫、凡尔赛、安心
6、前3秒钩子必须有冲击力，符合短视频爆款逻辑，直接戳中对应人群的痛点
7、输出格式必须是纯JSON数组，不要任何其他文字、解释、markdown格式
8、每个元素的字段必须严格是：title、emotion、audience、scene、hook
9、title格式必须是："版本X｜情绪+人群+场景"
{preference_context}

产品信息：{config.PRODUCT_NAMES[0]}

示例格式：
[
    {{
        "title": "版本1｜怀旧感慨+中年主妇+年终全屋大扫除",
        "emotion": "怀旧感慨",
        "audience": "中年主妇",
        "scene": "年终全屋深度大扫除",
        "hook": "20年前大扫除全家累到瘫，现在1台机器就搞定！"
    }}
]
"""
        
        # 使用 call_json 统一解析，自动处理 markdown 代码块等格式
        try:
            version_list = llm.call_json(prompt, temperature=0.7, max_tokens=3000)
        except Exception as json_err:
            # JSON 解析完全失败，尝试用普通调用 + 手动提取
            print(f"[版本列表] call_json 失败: {json_err}，尝试降级解析...")
            raw = llm.call(prompt, temperature=0.7, max_tokens=3000)
            version_list = llm._parse_json_response(raw)
        
        if not isinstance(version_list, list):
            # 如果返回的是 dict，尝试取其中的数组字段
            if isinstance(version_list, dict):
                for key in ["versions", "data", "items", "list", "results", "version_list"]:
                    if key in version_list and isinstance(version_list[key], list):
                        version_list = version_list[key]
                        break
                else:
                    raise Exception(f"生成的版本列表格式错误，返回类型: dict，keys: {list(version_list.keys())}")
            else:
                raise Exception(f"生成的版本列表格式错误，返回类型: {type(version_list).__name__}")
        
        if len(version_list) == 0:
            raise Exception("生成的版本列表为空")
        
        # 验证必需字段
        required_fields = ["title", "emotion", "audience", "scene", "hook"]
        for i, v in enumerate(version_list):
            for field in required_fields:
                if field not in v:
                    raise Exception(f"第{i+1}个版本缺少必需字段: {field}")
        
        return jsonify({
            "success": True,
            "data": version_list
        })
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/api/generate-scripts', methods=['POST'])
def api_generate_scripts():
    """生成脚本（异步）"""
    data = request.get_json()
    product_id = data.get('product_id')
    versions = data.get('versions', [])
    activity_key = data.get('activity_key', '日常')
    original_script = data.get('original_script', '')
    
    if not product_id:
        return jsonify({"success": False, "error": "缺少产品ID"}), 400
    
    if not versions:
        return jsonify({"success": False, "error": "请至少选择一个版本"}), 400
    
    # 生成任务ID
    task_id = str(uuid.uuid4())[:8]
    
    # 初始化任务状态
    generation_tasks[task_id] = {
        "status": "starting",
        "progress": 0,
        "total": len(versions),
        "current": 0,
        "results": {},
        "error": None
    }
    
    # 启动后台生成线程
    thread = threading.Thread(
        target=generate_scripts_async,
        args=(task_id, product_id, versions, activity_key, original_script)
    )
    thread.daemon = True
    thread.start()
    
    return jsonify({
        "success": True,
        "data": {
            "task_id": task_id,
            "message": "开始生成脚本"
        }
    })


@app.route('/api/generate-single-script', methods=['POST'])
def api_generate_single_script():
    """重新生成单个脚本（异步）"""
    data = request.get_json()
    product_id = data.get('product_id')
    version = data.get('version', {})
    activity_key = data.get('activity_key', '日常')
    original_script = data.get('original_script', '')
    
    if not product_id:
        return jsonify({"success": False, "error": "缺少产品ID"}), 400
    
    if not version:
        return jsonify({"success": False, "error": "缺少版本信息"}), 400
    
    # 生成任务ID
    task_id = str(uuid.uuid4())[:8]
    
    # 初始化任务状态
    generation_tasks[task_id] = {
        "status": "starting",
        "progress": 0,
        "total": 1,
        "current": 0,
        "results": {},
        "error": None
    }
    
    # 启动后台生成线程
    thread = threading.Thread(
        target=generate_single_script_async,
        args=(task_id, product_id, version, activity_key, original_script)
    )
    thread.daemon = True
    thread.start()
    
    return jsonify({
        "success": True,
        "data": {
            "task_id": task_id,
            "message": "开始生成脚本"
        }
    })


def generate_single_script_async(task_id, product_id, version, activity_key, original_script):
    """异步生成单个脚本"""
    pm = get_product_manager()
    generation_tasks[task_id]["status"] = "running"
    
    try:
        config = pm.get_product_config(product_id)
        product_path = pm.get_product_path(product_id)
        
        # 如果提供了自定义文案，写入临时文件
        if original_script:
            temp_script_path = os.path.join(product_path, "original_script_temp.txt")
            with open(temp_script_path, 'w', encoding='utf-8') as f:
                f.write(original_script)
            skeleton_parser = SkeletonParser(temp_script_path, product_id)
        else:
            script_path = os.path.join(product_path, "original_script.txt")
            skeleton_parser = SkeletonParser(script_path, product_id)
        
        # 解析骨架
        skeleton_parser.parse()
        
        # 初始化校验器
        validator = ScriptValidator(skeleton_parser)
        
        # 合规检查器
        custom_words_path = os.path.join(product_path, "compliance_words.py")
        if not os.path.exists(custom_words_path):
            custom_words_path = None
        compliance_checker = ComplianceChecker(custom_words_path=custom_words_path)
        
        # 初始化钩子评分器
        hooks_library_path = os.path.join(product_path, "hooks_library.json")
        hook_scorer = HookScorer(hooks_library_path)
        
        # 获取LLM
        llm = get_llm_provider()
        
        generation_tasks[task_id]["current"] = 1
        generation_tasks[task_id]["progress"] = 50
        
        version_title = version.get("title", "单版本")
        
        # 获取高分钩子作为参考
        reference_hooks = hook_scorer.get_top_hooks(count=3)
        reference_context = ""
        if reference_hooks:
            reference_context = "\n\n【参考高分钩子】（学习这些钩子的风格）：\n"
            for i, rh in enumerate(reference_hooks[:3], 1):
                reference_context += f"{i}. [{rh['hook']}] (评分:{rh['total_score']}, 人群:{rh['audience']}, 场景:{rh['scene']})\n"
        
        try:
            # 读取原始骨架
            origin_skeleton = skeleton_parser.original_content
            
            # 构建生成提示词
            prompt = f"""【核心铁律（违反即不合格）】
1、100%保留原版文案的所有结构、句式、语气、段落顺序和口语化表达，骨架丝毫不改
2、只替换：场景、痛点、产品细节、人群适配内容，不删、不改、不增原文任何句式
3、全程使用{config.PRODUCT_NAMES[0]}的固定参数，禁止编造任何产品信息
4、仿写原文风格：促销部分要简洁自然，只选1-2个核心卖点提及，不要堆砌所有卖点。参考原文风格："关键是今天XX为了迎接XX，直接给价格打到了XX，再给你拍一发X，喜欢的朋友赶紧来XX吧"
5、促销话术从以下固定内容中只选1-2个用，严禁全部堆砌：
   - 价格选一个：一字开头/直降福利/地板价/冰点价
   - 套餐：拍1发17
   - 赠品选一个：全套专用刷头/加长杆配件/专用清洁液
   - 保障选一个：七天无理由/全国联保/正品保障
   - 稀缺性选一个：工厂限量/限时福利/库存见底
   - 行动指令选一个：点击进直播间/赶紧冲/闭眼入/手慢无
6、开头前3秒钩子固定使用：{version['hook']}
7、目标人群：{version['audience']}，整体情绪：{version['emotion']}，核心场景：{version['scene']}
8、输出完整的短视频口播文案，风格接地气，符合带货节奏，促销部分要简洁有力
{reference_context}

【原版固定骨架】
{origin_skeleton}

【固定产品卖点（仅参考，不要全部堆砌）】
{getattr(config, 'CORE_SELLING_POINTS', [])}

【固定核心痛点（仅参考）】
{getattr(config, 'CORE_PAIN_POINTS', [])}
"""
            
            # 调用 LLM 生成（带重试机制）
            script = llm.call_with_retry(prompt, temperature=0.3, max_tokens=3000, max_retries=3)
            
            # 结构校验
            validation_result = validator.validate(script)
            
            # 合规检查
            compliance_result = compliance_checker.check(script)
            
            # 钩子评分
            hook_score_result = hook_scorer.score_hook(
                version["hook"],
                version["audience"],
                version["scene"],
                version.get("emotion")
            )
            
            generation_tasks[task_id]["results"][version_title] = {
                "version": version,
                "script": script,
                "validation": validation_result,
                "compliance": compliance_result,
                "hook_score": hook_score_result,
                "status": "success"
            }
            
            # 更新用户偏好
            update_user_preferences(product_id, version)
            
        except Exception as e:
            print(f"[错误] 单版本 {version_title} 生成失败: {e}")
            generation_tasks[task_id]["results"][version_title] = {
                "version": version,
                "script": None,
                "error": str(e),
                "status": "failed"
            }
        
        generation_tasks[task_id]["status"] = "completed"
        generation_tasks[task_id]["progress"] = 100
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        generation_tasks[task_id]["status"] = "failed"
        generation_tasks[task_id]["error"] = str(e)


def generate_scripts_async(task_id, product_id, versions, activity_key, original_script):
    """异步生成脚本"""
    pm = get_product_manager()
    generation_tasks[task_id]["status"] = "running"
    
    try:
        config = pm.get_product_config(product_id)
        product_path = pm.get_product_path(product_id)
        
        # 如果提供了自定义文案，写入临时文件
        if original_script:
            temp_script_path = os.path.join(product_path, "original_script_temp.txt")
            with open(temp_script_path, 'w', encoding='utf-8') as f:
                f.write(original_script)
            skeleton_parser = SkeletonParser(temp_script_path, product_id)
        else:
            script_path = os.path.join(product_path, "original_script.txt")
            skeleton_parser = SkeletonParser(script_path, product_id)
        
        # 解析骨架
        skeleton_parser.parse()
        
        # 初始化校验器
        validator = ScriptValidator(skeleton_parser)
        
        # 合规检查器：传入自定义违规词路径
        custom_words_path = os.path.join(product_path, "compliance_words.py")
        if not os.path.exists(custom_words_path):
            custom_words_path = None
        compliance_checker = ComplianceChecker(custom_words_path=custom_words_path)
        
        # 初始化钩子评分器
        hooks_library_path = os.path.join(product_path, "hooks_library.json")
        hook_scorer = HookScorer(hooks_library_path)
        
        # 获取LLM
        llm = get_llm_provider()
        
        # 获取高分钩子作为参考
        reference_hooks = hook_scorer.get_top_hooks(count=3)
        reference_context = ""
        if reference_hooks:
            reference_context = "\n\n【参考高分钩子】（学习这些钩子的风格）：\n"
            for i, rh in enumerate(reference_hooks[:3], 1):
                reference_context += f"{i}. [{rh['hook']}] (评分:{rh['total_score']}, 人群:{rh['audience']}, 场景:{rh['scene']})\n"
        
        results = {}
        
        for idx, version in enumerate(versions):
            generation_tasks[task_id]["current"] = idx + 1
            generation_tasks[task_id]["progress"] = int((idx / len(versions)) * 100)
            
            version_title = version.get("title", f"版本{idx+1}")
            
            try:
                # 读取原始骨架
                origin_skeleton = skeleton_parser.original_content
                
                # 构建生成提示词
                prompt = f"""【核心铁律（违反即不合格）】
1、100%保留原版文案的所有结构、句式、语气、段落顺序和口语化表达，骨架丝毫不改
2、只替换：场景、痛点、产品细节、人群适配内容，不删、不改、不增原文任何句式
3、全程使用{config.PRODUCT_NAMES[0]}的固定参数，禁止编造任何产品信息
4、仿写原文风格：促销部分要简洁自然，只选1-2个核心卖点提及，不要堆砌所有卖点。参考原文风格："关键是今天XX为了迎接XX，直接给价格打到了XX，再给你拍一发X，喜欢的朋友赶紧来XX吧"
5、促销话术从以下固定内容中只选1-2个用，严禁全部堆砌：
   - 价格选一个：一字开头/直降福利/地板价/冰点价
   - 套餐：拍1发17
   - 赠品选一个：全套专用刷头/加长杆配件/专用清洁液
   - 保障选一个：七天无理由/全国联保/正品保障
   - 稀缺性选一个：工厂限量/限时福利/库存见底
   - 行动指令选一个：点击进直播间/赶紧冲/闭眼入/手慢无
6、开头前3秒钩子固定使用：{version['hook']}
7、目标人群：{version['audience']}，整体情绪：{version['emotion']}，核心场景：{version['scene']}
8、输出完整的短视频口播文案，风格接地气，符合带货节奏，促销部分要简洁有力
{reference_context}

【原版固定骨架】
{origin_skeleton}

【固定产品卖点（仅参考，不要全部堆砌）】
{getattr(config, 'CORE_SELLING_POINTS', [])}

【固定核心痛点（仅参考）】
{getattr(config, 'CORE_PAIN_POINTS', [])}
"""
                
                # 调用 LLM 生成（带重试机制）
                script = llm.call_with_retry(prompt, temperature=0.3, max_tokens=3000, max_retries=3)
                
                # 结构校验
                validation_result = validator.validate(script)
                
                # 合规检查
                compliance_result = compliance_checker.check(script)
                
                # 钩子评分
                hook_score_result = hook_scorer.score_hook(
                    version["hook"],
                    version["audience"],
                    version["scene"],
                    version.get("emotion")
                )
                
                results[version_title] = {
                    "version": version,
                    "script": script,
                    "validation": validation_result,
                    "compliance": compliance_result,
                    "hook_score": hook_score_result,
                    "status": "success"
                }
                
                # 更新用户偏好
                update_user_preferences(product_id, version)
                
            except Exception as e:
                print(f"[错误] 版本 {version_title} 生成失败: {e}")
                results[version_title] = {
                    "version": version,
                    "script": None,
                    "error": str(e),
                    "status": "failed"
                }
            
            # 请求间隔
            import time as time_module
            time_module.sleep(REQUEST_INTERVAL)
        
        generation_tasks[task_id]["results"] = results
        generation_tasks[task_id]["status"] = "completed"
        generation_tasks[task_id]["progress"] = 100
        
        # 保存到历史记录
        save_to_history(task_id, product_id, config, versions, results)
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        generation_tasks[task_id]["status"] = "failed"
        generation_tasks[task_id]["error"] = str(e)


def save_to_history(task_id, product_id, config, versions, results):
    """保存生成结果到历史记录"""
    run_id = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + task_id
    run_dir = os.path.join(HISTORY_DIR, run_id)
    os.makedirs(run_dir, exist_ok=True)
    
    # 保存版本列表
    version_list_path = os.path.join(run_dir, "version_list.json")
    with open(version_list_path, "w", encoding="utf-8") as f:
        json.dump(versions, f, ensure_ascii=False, indent=2)
    
    # 保存每个版本的脚本
    all_scripts = []
    for version_title, result in results.items():
        version_num = version_title.split("｜")[0] if "｜" in version_title else version_title
        script_filename = f"{version_num}.txt"
        script_path = os.path.join(run_dir, script_filename)
        
        script_content = result.get("script", "")
        if script_content:
            with open(script_path, "w", encoding="utf-8") as f:
                f.write(f"版本：{result['version'].get('title', version_title)}\n")
                f.write(f"人群：{result['version'].get('audience', 'N/A')}\n")
                f.write(f"场景：{result['version'].get('scene', 'N/A')}\n")
                f.write(f"情绪：{result['version'].get('emotion', 'N/A')}\n")
                f.write(f"钩子：{result['version'].get('hook', 'N/A')}\n")
                f.write("-" * 40 + "\n\n")
                f.write(script_content)
            
            # 保存详细报告
            report_filename = f"{version_num}_report.json"
            report_path = os.path.join(run_dir, report_filename)
            with open(report_path, "w", encoding="utf-8") as f:
                json.dump({
                    "version": result["version"],
                    "validation": result.get("validation", {}),
                    "compliance": result.get("compliance", {}),
                    "hook_score": result.get("hook_score", {})
                }, f, ensure_ascii=False, indent=2)
        
        all_scripts.append({
            "title": version_title,
            "script": script_content,
            "path": script_path,
            "status": result.get("status", "unknown")
        })
    
    # 保存汇总报告
    summary = {
        "run_id": run_id,
        "timestamp": datetime.now().isoformat(),
        "product_id": product_id,
        "product_name": config.PRODUCT_NAMES[0],
        "total_versions": len(results),
        "successful": sum(1 for r in results.values() if r.get("status") == "success"),
        "failed": sum(1 for r in results.values() if r.get("status") != "success"),
        "scripts": all_scripts
    }
    
    summary_path = os.path.join(run_dir, "summary.json")
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    
    # 生成 Markdown 汇总
    md_path = os.path.join(run_dir, "all_scripts.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(f"# 短视频脚本生成结果\n\n")
        f.write(f"**产品**: {config.PRODUCT_NAMES[0]}\n")
        f.write(f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"**版本数量**: {len(results)}\n\n")
        f.write("---\n\n")
        
        for version_title, result in results.items():
            if result.get("script"):
                version_info = result.get("version", {})
                hook_score = result.get("hook_score", {})
                
                f.write(f"## {version_title}\n\n")
                f.write(f"**人群**: {version_info.get('audience', 'N/A')} | ")
                f.write(f"**场景**: {version_info.get('scene', 'N/A')} | ")
                f.write(f"**情绪**: {version_info.get('emotion', 'N/A')}\n\n")
                f.write(f"**钩子**: {version_info.get('hook', 'N/A')}\n\n")
                f.write(f"**钩子评分**: {hook_score.get('total_score', 'N/A')}\n\n")
                f.write("**脚本内容**:\n\n")
                f.write("```\n")
                f.write(result["script"])
                f.write("\n```\n\n")
                f.write("---\n\n")
    
    # 更新任务状态
    generation_tasks[task_id]["run_id"] = run_id
    print(f"[保存] 结果已保存到: {run_dir}")


# ==================== 钩子评分 API ====================

@app.route('/api/hooks/rate', methods=['POST'])
def api_rate_hook():
    """对钩子进行评分反馈"""
    data = request.get_json()
    product_id = data.get('product_id')
    hook = data.get('hook', '')
    feedback = data.get('feedback', 0)  # 1: 踩, 2: 点赞
    audience = data.get('audience', '')
    scene = data.get('scene', '')
    emotion = data.get('emotion', '')
    
    if not product_id:
        return jsonify({"success": False, "error": "缺少产品ID"}), 400
    
    if not hook:
        return jsonify({"success": False, "error": "缺少钩子内容"}), 400
    
    pm = get_product_manager()
    
    try:
        product_path = pm.get_product_path(product_id)
        hooks_library_path = os.path.join(product_path, "hooks_library.json")
        
        # 确保目录存在
        os.makedirs(product_path, exist_ok=True)
        
        # 加载或初始化钩子库
        hooks_library = []
        if os.path.exists(hooks_library_path):
            with open(hooks_library_path, 'r', encoding='utf-8') as f:
                hooks_library = json.load(f)
        
        # 查找或创建钩子记录
        hook_record = None
        for h in hooks_library:
            if h.get('hook') == hook:
                hook_record = h
                break
        
        if hook_record:
            # 更新已有记录
            if feedback == 2:  # 点赞
                hook_record['user_likes'] = hook_record.get('user_likes', 0) + 1
                # 调整总分向上
                current_score = hook_record.get('total_score', 7)
                hook_record['total_score'] = min(10, current_score + 0.5)
            elif feedback == 1:  # 踩
                hook_record['user_dislikes'] = hook_record.get('user_dislikes', 0) + 1
                # 调整总分向下
                current_score = hook_record.get('total_score', 7)
                hook_record['total_score'] = max(1, current_score - 1)
        else:
            # 创建新记录
            initial_score = 9.0 if feedback == 2 else 5.0
            hook_record = {
                "hook": hook,
                "audience": audience,
                "scene": scene,
                "emotion": emotion,
                "scores": {"impact": 7, "audience_match": 7, "scene_match": 7},
                "total_score": initial_score,
                "feedback": "用户反馈",
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "user_likes": 1 if feedback == 2 else 0,
                "user_dislikes": 1 if feedback == 1 else 0
            }
            hooks_library.append(hook_record)
        
        # 按评分排序
        hooks_library.sort(key=lambda x: x.get("total_score", 0), reverse=True)
        
        # 保存
        with open(hooks_library_path, 'w', encoding='utf-8') as f:
            json.dump(hooks_library, f, ensure_ascii=False, indent=2)
        
        return jsonify({
            "success": True,
            "data": {
                "message": "评分已更新",
                "new_score": hook_record.get('total_score', 7)
            }
        })
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/api/hooks/<product_id>')
def api_get_hooks(product_id):
    """获取钩子库"""
    pm = get_product_manager()
    
    try:
        product_path = pm.get_product_path(product_id)
        hooks_library_path = os.path.join(product_path, "hooks_library.json")
        
        hooks_library = []
        if os.path.exists(hooks_library_path):
            with open(hooks_library_path, 'r', encoding='utf-8') as f:
                hooks_library = json.load(f)
        
        # 按评分排序
        hooks_library.sort(key=lambda x: x.get("total_score", 0), reverse=True)
        
        return jsonify({
            "success": True,
            "data": hooks_library
        })
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/api/hooks/add', methods=['POST'])
def api_add_hook():
    """手动添加钩子"""
    data = request.get_json()
    product_id = data.get('product_id')
    hook = data.get('hook', '')
    audience = data.get('audience', '')
    scene = data.get('scene', '')
    emotion = data.get('emotion', '')
    
    if not product_id:
        return jsonify({"success": False, "error": "缺少产品ID"}), 400
    
    if not hook:
        return jsonify({"success": False, "error": "缺少钩子内容"}), 400
    
    pm = get_product_manager()
    
    try:
        product_path = pm.get_product_path(product_id)
        hooks_library_path = os.path.join(product_path, "hooks_library.json")
        
        # 确保目录存在
        os.makedirs(product_path, exist_ok=True)
        
        # 加载或初始化钩子库
        hooks_library = []
        if os.path.exists(hooks_library_path):
            with open(hooks_library_path, 'r', encoding='utf-8') as f:
                hooks_library = json.load(f)
        
        # 检查是否已存在
        for h in hooks_library:
            if h.get('hook') == hook:
                return jsonify({"success": False, "error": "该钩子已存在"}), 400
        
        # 添加新钩子
        hook_record = {
            "hook": hook,
            "audience": audience,
            "scene": scene,
            "emotion": emotion,
            "scores": {"impact": 7, "audience_match": 7, "scene_match": 7},
            "total_score": 7.0,
            "feedback": "手动添加",
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "user_likes": 0,
            "user_dislikes": 0
        }
        hooks_library.append(hook_record)
        
        # 按评分排序
        hooks_library.sort(key=lambda x: x.get("total_score", 0), reverse=True)
        
        # 保存
        with open(hooks_library_path, 'w', encoding='utf-8') as f:
            json.dump(hooks_library, f, ensure_ascii=False, indent=2)
        
        return jsonify({
            "success": True,
            "data": {
                "message": "钩子添加成功",
                "hook": hook_record
            }
        })
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/api/hooks/delete', methods=['POST'])
def api_delete_hook():
    """删除钩子"""
    data = request.get_json()
    product_id = data.get('product_id')
    hook = data.get('hook', '')
    
    if not product_id:
        return jsonify({"success": False, "error": "缺少产品ID"}), 400
    
    if not hook:
        return jsonify({"success": False, "error": "缺少钩子内容"}), 400
    
    pm = get_product_manager()
    
    try:
        product_path = pm.get_product_path(product_id)
        hooks_library_path = os.path.join(product_path, "hooks_library.json")
        
        if not os.path.exists(hooks_library_path):
            return jsonify({"success": False, "error": "钩子库不存在"}), 400
        
        # 加载钩子库
        with open(hooks_library_path, 'r', encoding='utf-8') as f:
            hooks_library = json.load(f)
        
        # 移除指定钩子
        original_count = len(hooks_library)
        hooks_library = [h for h in hooks_library if h.get('hook') != hook]
        
        if len(hooks_library) == original_count:
            return jsonify({"success": False, "error": "未找到该钩子"}), 400
        
        # 保存
        with open(hooks_library_path, 'w', encoding='utf-8') as f:
            json.dump(hooks_library, f, ensure_ascii=False, indent=2)
        
        return jsonify({
            "success": True,
            "data": {"message": "钩子删除成功"}
        })
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


# ==================== 偏好学习 API ====================

def load_user_preferences(product_id):
    """加载用户偏好"""
    pm = get_product_manager()
    product_path = pm.get_product_path(product_id)
    prefs_path = os.path.join(product_path, "user_preferences.json")
    
    if os.path.exists(prefs_path):
        try:
            with open(prefs_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            pass
    
    return {
        "top_audiences": [],
        "top_scenes": [],
        "top_emotions": [],
        "top_hooks": [],
        "total_generations": 0,
        "last_updated": None
    }


def update_user_preferences(product_id, version):
    """更新用户偏好"""
    pm = get_product_manager()
    product_path = pm.get_product_path(product_id)
    prefs_path = os.path.join(product_path, "user_preferences.json")
    
    # 确保目录存在
    os.makedirs(product_path, exist_ok=True)
    
    # 加载现有偏好
    prefs = load_user_preferences(product_id)
    
    # 更新统计
    prefs['total_generations'] = prefs.get('total_generations', 0) + 1
    prefs['last_updated'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # 更新人群偏好
    audience = version.get('audience', '')
    if audience:
        top_audiences = prefs.get('top_audiences', [])
        if audience in top_audiences:
            # 移到前面
            top_audiences.remove(audience)
        top_audiences.insert(0, audience)
        prefs['top_audiences'] = top_audiences[:10]  # 保留前10个
    
    # 更新场景偏好
    scene = version.get('scene', '')
    if scene:
        top_scenes = prefs.get('top_scenes', [])
        if scene in top_scenes:
            top_scenes.remove(scene)
        top_scenes.insert(0, scene)
        prefs['top_scenes'] = top_scenes[:10]
    
    # 更新情绪偏好
    emotion = version.get('emotion', '')
    if emotion:
        top_emotions = prefs.get('top_emotions', [])
        if emotion in top_emotions:
            top_emotions.remove(emotion)
        top_emotions.insert(0, emotion)
        prefs['top_emotions'] = top_emotions[:10]
    
    # 更新钩子偏好（保存高分钩子）
    hook = version.get('hook', '')
    if hook:
        top_hooks = prefs.get('top_hooks', [])
        hook_entry = {
            'hook': hook,
            'audience': audience,
            'scene': scene,
            'emotion': emotion
        }
        # 检查是否已存在
        hook_exists = False
        for i, h in enumerate(top_hooks):
            if h.get('hook') == hook:
                top_hooks[i] = hook_entry
                hook_exists = True
                break
        if not hook_exists:
            top_hooks.insert(0, hook_entry)
        prefs['top_hooks'] = top_hooks[:20]  # 保留前20个
    
    # 保存
    with open(prefs_path, 'w', encoding='utf-8') as f:
        json.dump(prefs, f, ensure_ascii=False, indent=2)


@app.route('/api/preferences/<product_id>')
def api_get_preferences(product_id):
    """获取用户偏好"""
    prefs = load_user_preferences(product_id)
    return jsonify({"success": True, "data": prefs})


# ==================== 任务状态 API ====================

@app.route('/api/task/<task_id>')
def api_task_status(task_id):
    """获取任务状态"""
    if task_id not in generation_tasks:
        return jsonify({"success": False, "error": "任务不存在"}), 404
    
    task = generation_tasks[task_id]
    return jsonify({
        "success": True,
        "data": {
            "status": task["status"],
            "progress": task["progress"],
            "total": task["total"],
            "current": task["current"],
            "error": task.get("error"),
            "run_id": task.get("run_id")
        }
    })


@app.route('/api/task/<task_id>/results')
def api_task_results(task_id):
    """获取任务结果"""
    if task_id not in generation_tasks:
        return jsonify({"success": False, "error": "任务不存在"}), 404
    
    task = generation_tasks[task_id]
    
    if task["status"] != "completed":
        return jsonify({
            "success": False,
            "error": "任务尚未完成",
            "status": task["status"]
        }), 400
    
    return jsonify({
        "success": True,
        "data": {
            "results": task["results"],
            "run_id": task.get("run_id")
        }
    })


# ==================== 历史记录 API ====================

@app.route('/api/history')
def api_history():
    """获取历史记录列表"""
    history_list = get_all_history()
    return jsonify({"success": True, "data": history_list})


@app.route('/api/history/<run_id>')
def api_history_detail(run_id):
    """获取历史记录详情"""
    run_path = os.path.join(HISTORY_DIR, run_id)
    summary_path = os.path.join(run_path, "summary.json")
    
    if not os.path.exists(summary_path):
        return jsonify({"success": False, "error": "记录不存在"}), 404
    
    with open(summary_path, 'r', encoding='utf-8') as f:
        summary = json.load(f)
    
    return jsonify({"success": True, "data": summary})


@app.route('/api/history/<run_id>', methods=['DELETE'])
def api_history_delete(run_id):
    """删除历史记录"""
    run_path = os.path.join(HISTORY_DIR, run_id)
    
    if not os.path.exists(run_path):
        return jsonify({"success": False, "error": "记录不存在"}), 404
    
    try:
        import shutil
        shutil.rmtree(run_path)
        return jsonify({"success": True, "message": "删除成功"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/api/download/<run_id>')
def api_download(run_id):
    """下载历史记录"""
    run_path = os.path.join(HISTORY_DIR, run_id)
    md_path = os.path.join(run_path, "all_scripts.md")
    
    if not os.path.exists(md_path):
        return "文件不存在", 404
    
    return send_file(
        md_path,
        mimetype='text/markdown',
        as_attachment=True,
        download_name=f'scripts_{run_id}.md'
    )


# ==================== 辅助函数 ====================

def get_all_history():
    """获取所有历史记录"""
    if not os.path.exists(HISTORY_DIR):
        return []
    
    runs = sorted(os.listdir(HISTORY_DIR), reverse=True)
    history_list = []
    
    for run_id in runs:
        run_path = os.path.join(HISTORY_DIR, run_id)
        summary_path = os.path.join(run_path, "summary.json")
        
        if os.path.exists(summary_path):
            with open(summary_path, "r", encoding="utf-8") as f:
                summary = json.load(f)
            history_list.append({
                "run_id": run_id,
                "timestamp": summary.get("timestamp", run_id),
                "product_name": summary.get("product_name", "未知"),
                "total_versions": summary.get("total_versions", 0),
                "successful": summary.get("successful", 0),
                "failed": summary.get("failed", 0)
            })
    
    return history_list


def get_recent_history(count=5):
    """获取最近的历史记录"""
    all_history = get_all_history()
    return all_history[:count]


def load_activity_templates():
    """加载活动模板"""
    return {
        "日常": {"name": "日常优惠", "description": "无特定活动，日常促销"},
        "618": {"name": "618大促", "description": "年中618活动"},
        "双11": {"name": "双11全球狂欢节", "description": "年末双11活动"},
        "年货节": {"name": "年货节", "description": "年前年货采购"},
        "年终大促": {"name": "年终大促", "description": "年末清仓大促"},
        "新品上新": {"name": "新品首发", "description": "新品上市活动"},
        "工厂直发": {"name": "工厂直销", "description": "工厂源头价"},
        "线下展会": {"name": "线下展会特惠", "description": "展会现场活动"},
        "国庆": {"name": "国庆黄金周", "description": "国庆假期活动"},
        "圣诞元旦": {"name": "圣诞元旦双节", "description": "年末节日活动"}
    }


# ==================== 启动应用 ====================

if __name__ == '__main__':
    print("\n" + "="*60)
    print("   🎬 短视频脚本生成器 Web 服务")
    print("="*60)
    print("\n启动服务...")
    print("浏览器打开: http://localhost:5000")
    print("按 Ctrl+C 停止服务\n")
    
    app.run(host='0.0.0.0', port=5000, debug=True)
