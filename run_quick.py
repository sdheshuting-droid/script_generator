# -*- coding: utf-8 -*-
"""
快速运行脚本 - 逐步执行避免超时
"""
import os
import sys
import json
import time
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from llm_provider import LLMProvider
from skeleton_parser import SkeletonParser
from validator import ScriptValidator
from compliance import ComplianceChecker
from scoring import HookScorer
import importlib.util

# 配置
DEFAULT_API_URL = "https://ark.cn-beijing.volces.com/api/v3/chat/completions"
DEFAULT_API_KEY = "0b831e0f-e0b2-43ac-ae06-776136a2c1ef"
DEFAULT_MODEL_NAME = "doubao-seed-2-0-lite-260215"
GENERATE_COUNT = 10
MAX_WORKERS = 3
REQUEST_INTERVAL = 2

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
HISTORY_DIR = os.path.join(BASE_DIR, "history")
os.makedirs(HISTORY_DIR, exist_ok=True)

PRODUCT_ID = "7902_donlim_steam_glove"
PRODUCT_PATH = os.path.join(BASE_DIR, "products", PRODUCT_ID)

print("="*60)
print("🎬 短视频脚本生成器 - 快速运行")
print("="*60)

# ==================== 步骤1: 加载配置和LLM ====================
print("\n[步骤1] 初始化...")

# 加载产品配置
config_path = os.path.join(PRODUCT_PATH, "config.py")
spec = importlib.util.spec_from_file_location("config", config_path)
config = importlib.util.module_from_spec(spec)
spec.loader.exec_module(config)

print(f"  ✅ 产品: {config.PRODUCT_NAMES[0]}")

# 初始化LLM
llm = LLMProvider()
if not llm.is_available():
    llm._setup_provider("volcengine", DEFAULT_API_KEY)
    llm.model_name = DEFAULT_MODEL_NAME
    llm.api_url = DEFAULT_API_URL
print(f"  ✅ LLM: {llm.provider_config['name']} / {llm.model_name}")

# ==================== 步骤2: 解析骨架 ====================
print("\n[步骤2] 解析原始文案骨架...")
original_script_path = os.path.join(PRODUCT_PATH, "original_script.txt")
with open(original_script_path, "r", encoding="utf-8") as f:
    original_content = f.read()
print(f"  ✅ 已读取原始文案 ({len(original_content)} 字符)")

# ==================== 步骤3: 生成版本列表 ====================
print("\n[步骤3] 生成版本列表...")

prompt = f"""你是顶级短视频编导，请严格按照要求生成{GENERATE_COUNT}个不同的短视频脚本版本参数。

**必须严格按照以下JSON数组格式输出，包含且仅包含{GENERATE_COUNT}个版本对象，不要有任何额外文字：**

```json
[
    {{
        "title": "版本1｜情绪+人群+场景",
        "emotion": "情绪类型",
        "audience": "目标人群",
        "scene": "使用场景",
        "hook": "前3秒钩子"
    }},
    {{
        "title": "版本2｜情绪+人群+场景",
        "emotion": "情绪类型",
        "audience": "目标人群",
        "scene": "使用场景",
        "hook": "前3秒钩子"
    }}
    ... 共{GENERATE_COUNT}个版本
]
```

**关键要求：**
1. 每个版本必须包含不同的情绪、人群、场景、钩子
2. 情绪可选：怀旧、吐槽、焦虑、轻奢、气愤、科普、暖心、猎奇、崩溃、紧迫、凡尔赛、安心
3. 目标人群必须从以下列表中选择：{getattr(config, 'TARGET_AUDIENCES', [])}
4. 场景必须从以下列表中选择或合理扩展：{getattr(config, 'HIGH_FREQUENCY_SCENES', [])}
5. 前3秒钩子必须有冲击力，符合短视频爆款逻辑，直接戳中人群痛点
6. title格式："版本X｜情绪+人群+场景"

产品信息：{config.PRODUCT_NAMES[0]}
"""

response = llm.call(prompt, temperature=0.7, max_tokens=3000, json_mode=True)
content = response.strip()
print(f"  [调试] LLM原始返回: {content[:800]}...")

# 尝试多种方式解析JSON
version_list = None

# 方法1: 尝试直接解析
try:
    version_list = json.loads(content)
except:
    pass

# 方法2: 尝试提取JSON数组部分
if version_list is None:
    import re
    # 查找JSON数组
    array_pattern = r'\[\s*\{.*\}\s*\]'
    match = re.search(array_pattern, content, re.DOTALL)
    if match:
        try:
            version_list = json.loads(match.group(0))
        except:
            pass

# 方法3: 逐个提取版本对象
if version_list is None or not isinstance(version_list, list):
    import re
    matches = re.findall(
        r'\{\s*"title":\s*"([^"]+)"\s*,\s*"emotion":\s*"([^"]+)"\s*,\s*"audience":\s*"([^"]+)"\s*,\s*"scene":\s*"([^"]+)"\s*,\s*"hook":\s*"([^"]+)"\s*\}',
        content
    )
    if matches:
        version_list = [
            {
                "title": m[0],
                "emotion": m[1],
                "audience": m[2],
                "scene": m[3],
                "hook": m[4]
            }
            for m in matches
        ]
        print(f"  [方法3] 通过正则提取到 {len(version_list)} 个版本")

if version_list is None:
    raise Exception(f"无法解析版本列表，原始内容: {content[:500]}")

# 确保是列表格式
if isinstance(version_list, dict):
    version_list = [version_list]
if len(version_list) == 0:
    raise Exception("版本列表为空")

print(f"  ✅ 成功解析 {len(version_list)} 个版本")

for i, v in enumerate(version_list, 1):
    print(f"      版本{i}：{v['title']}")

# ==================== 步骤4: 并行生成脚本 ====================
print("\n[步骤4] 并行生成脚本...")

def generate_script(version, idx):
    """生成单个脚本"""
    try:
        print(f"  [生成中] 版本{idx}: {version['title']}")
        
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

【原版固定骨架】
{original_content}

【固定产品卖点（仅参考，不要全部堆砌）】
{getattr(config, 'CORE_SELLING_POINTS', [])}

【固定核心痛点（仅参考）】
{getattr(config, 'CORE_PAIN_POINTS', [])}
"""
        
        script = llm.call(prompt, temperature=0.3, max_tokens=3000)
        
        print(f"  [完成] 版本{idx}: {version['title']}")
        return {
            "version": version,
            "script": script,
            "status": "success"
        }
    except Exception as e:
        print(f"  [错误] 版本{idx}: {str(e)}")
        return {
            "version": version,
            "script": None,
            "error": str(e),
            "status": "failed"
        }

# 并行执行
from concurrent.futures import ThreadPoolExecutor, as_completed
results = {}

with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
    futures = {
        executor.submit(generate_script, version, idx): idx
        for idx, version in enumerate(version_list, 1)
    }
    
    for future in as_completed(futures):
        idx = futures[future]
        try:
            result = future.result()
            version_title = result.get("version", {}).get("title", f"版本{idx}")
            results[version_title] = result
        except Exception as e:
            print(f"  [错误] 版本{idx}执行异常: {str(e)}")
        
        time.sleep(REQUEST_INTERVAL)

# ==================== 步骤5: 保存结果 ====================
print("\n[步骤5] 保存结果...")

run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
run_dir = os.path.join(HISTORY_DIR, run_id)
os.makedirs(run_dir, exist_ok=True)

# 保存版本列表
with open(os.path.join(run_dir, "version_list.json"), "w", encoding="utf-8") as f:
    json.dump(version_list, f, ensure_ascii=False, indent=2)

# 保存每个脚本
all_scripts = []
for version_title, result in results.items():
    version_num = version_title.split("｜")[0] if "｜" in version_title else version_title
    script_filename = f"{version_num}.txt"
    script_path = os.path.join(run_dir, script_filename)
    
    if result.get("script"):
        with open(script_path, "w", encoding="utf-8") as f:
            f.write(f"版本：{result['version'].get('title', version_title)}\n")
            f.write(f"人群：{result['version'].get('audience', 'N/A')}\n")
            f.write(f"场景：{result['version'].get('scene', 'N/A')}\n")
            f.write(f"情绪：{result['version'].get('emotion', 'N/A')}\n")
            f.write(f"钩子：{result['version'].get('hook', 'N/A')}\n")
            f.write("-" * 40 + "\n\n")
            f.write(result["script"])
    
    all_scripts.append({
        "title": version_title,
        "script": result.get("script", ""),
        "path": script_path,
        "status": result.get("status", "unknown")
    })

# 保存汇总
summary = {
    "run_id": run_id,
    "timestamp": datetime.now().isoformat(),
    "product_id": PRODUCT_ID,
    "product_name": config.PRODUCT_NAMES[0],
    "total_versions": len(results),
    "successful": sum(1 for r in results.values() if r.get("status") == "success"),
    "scripts": all_scripts
}

with open(os.path.join(run_dir, "summary.json"), "w", encoding="utf-8") as f:
    json.dump(summary, f, ensure_ascii=False, indent=2)

# 生成Markdown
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
            f.write(f"## {version_title}\n\n")
            f.write(f"**人群**: {version_info.get('audience', 'N/A')} | ")
            f.write(f"**场景**: {version_info.get('scene', 'N/A')} | ")
            f.write(f"**情绪**: {version_info.get('emotion', 'N/A')}\n\n")
            f.write(f"**钩子**: {version_info.get('hook', 'N/A')}\n\n")
            f.write("**脚本内容**:\n\n")
            f.write("```\n")
            f.write(result["script"])
            f.write("\n```\n\n")
            f.write("---\n\n")

print(f"  ✅ 结果已保存到: {run_dir}")

# ==================== 输出结果 ====================
print("\n" + "="*60)
print("📊 生成结果摘要")
print("="*60)

success_count = sum(1 for r in results.values() if r.get("status") == "success")
print(f"总计: {len(results)} | 成功: {success_count} | 失败: {len(results) - success_count}")

print("\n📜 生成的脚本列表:")
for version_title, result in results.items():
    status = "✅" if result.get("status") == "success" else "❌"
    print(f"  {status} {version_title}")

print(f"\n💾 保存位置: {run_dir}")

# ==================== 输出所有脚本内容 ====================
print("\n" + "="*60)
print("📝 所有生成脚本内容")
print("="*60)

for idx, (version_title, result) in enumerate(results.items(), 1):
    if result.get("script"):
        print(f"\n{'='*60}")
        print(f"【{version_title}】")
        version_info = result.get("version", {})
        print(f"人群: {version_info.get('audience', 'N/A')}")
        print(f"场景: {version_info.get('scene', 'N/A')}")
        print(f"情绪: {version_info.get('emotion', 'N/A')}")
        print(f"钩子: {version_info.get('hook', 'N/A')}")
        print("-" * 40)
        print(result["script"])
        print("="*60)
