# -*- coding: utf-8 -*-
import json
import time
import requests
import os
import sys
import argparse
import importlib.util

# ==================== 全局配置 ====================
API_URL = "https://ark.cn-beijing.volces.com/api/v3/chat/completions"
API_KEY = "0b831e0f-e0b2-43ac-ae06-776136a2c1ef"
MODEL_NAME = "doubao-seed-2-0-lite-260215"

GENERATE_COUNT = 10

# 默认路径
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_DIR = os.path.join(BASE_DIR, "config")
VERSION_LIST_FILE = os.path.join(BASE_DIR, "auto_generated_version_list.py")
FINAL_SCRIPTS_FILE = os.path.join(BASE_DIR, "爆款脚本_自动生成.md")

# ==================== 产品配置映射 ====================
PRODUCT_CONFIGS = {
    "7901": "donlim_whole_house_7901_config",
    "7902": "donlim_steam_glove_7902_config",
}

def load_product_config(product_id):
    """动态加载产品配置"""
    if product_id not in PRODUCT_CONFIGS:
        raise ValueError(f"不支持的产品ID: {product_id}，可选: {list(PRODUCT_CONFIGS.keys())}")
    
    config_module = PRODUCT_CONFIGS[product_id]
    config_path = os.path.join(CONFIG_DIR, f"{config_module}.py")
    
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"配置文件不存在: {config_path}")
    
    spec = importlib.util.spec_from_file_location(config_module, config_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    
    return module

# ==================== 第一步：生成版本列表 ====================
def generate_version_list(product_config, origin_script_file):
    print("[第一步] 正在生成版本列表...")
    
    # 读取原始文案
    if not os.path.exists(origin_script_file):
        raise FileNotFoundError(f"原始文案文件不存在: {origin_script_file}")
    
    with open(origin_script_file, "r", encoding="utf-8") as f:
        origin_content = f.read()
    
    prompt = f"""
你是顶级短视频编导，请按照以下要求生成{GENERATE_COUNT}个不同的短视频脚本版本参数。

要求：
1、每个版本必须包含：情绪变化、人群变化、场景变化、全新的前3秒钩子
2、严格避免重复表达，每个版本的情绪、人群、场景、钩子都不能重复
3、目标人群必须从以下列表中选择：{product_config.TARGET_AUDIENCES}
4、场景必须从以下列表中选择：{product_config.HIGH_FREQUENCY_SCENES}
5、情绪必须是短视频带货常用的情绪：怀旧、吐槽、焦虑、轻奢、气愤、科普、暖心、猎奇、崩溃、紧迫、凡尔赛、安心
6、前3秒钩子必须有冲击力，符合短视频爆款逻辑，直接戳中对应人群的痛点
7、输出格式必须是纯JSON数组，不要任何其他文字、解释、markdown格式
8、每个元素的字段必须严格是：title、emotion、audience、scene、hook
9、title格式必须是："版本X｜情绪+人群+场景"

产品信息：{product_config.PRODUCT_NAMES[0]}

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
    
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    
    data = {
        "model": MODEL_NAME,
        "temperature": 0.7,
        "max_tokens": 2000,
        "messages": [{"role": "user", "content": prompt}]
    }
    
    try:
        response = requests.post(API_URL, headers=headers, json=data, timeout=300)
        response.raise_for_status()
        response_json = response.json()
        
        if "error" in response_json:
            raise Exception(f"API返回错误: {response_json.get('error', {}).get('message', '未知错误')}")
        
        if "choices" not in response_json or not response_json["choices"]:
            raise Exception(f"API返回格式错误: {response_json}")
        
        content = response_json["choices"][0]["message"]["content"].strip()
        if content.startswith("```"):
            content = content.split("```")[1]
            if content.startswith("json"):
                content = content[4:]
        version_list = json.loads(content.strip())
        
        if not isinstance(version_list, list) or len(version_list) == 0:
            raise Exception("生成的版本列表格式错误，不是非空数组")
        
        required_fields = ["title", "emotion", "audience", "scene", "hook"]
        for i, v in enumerate(version_list):
            for field in required_fields:
                if field not in v:
                    raise Exception(f"第{i+1}个版本缺少必需字段: {field}")
                    
    except requests.exceptions.RequestException as e:
        raise Exception(f"API请求失败: {str(e)}")
    except json.JSONDecodeError as e:
        raise Exception(f"JSON解析失败: {str(e)}\n原始内容: {content if 'content' in locals() else '未知'}")
    
    # 保存为Python文件
    with open(VERSION_LIST_FILE, "w", encoding="utf-8") as f:
        f.write("# -*- coding: utf-8 -*-\n")
        f.write("# 自动生成的版本列表\n\n")
        f.write("VERSION_LIST = ")
        f.write(json.dumps(version_list, ensure_ascii=False, indent=4))
        f.write("\n")
    
    print(f"[完成] 版本列表已保存到：{VERSION_LIST_FILE}")
    
    # 显示版本列表
    print("\n生成的版本列表：")
    for i, v in enumerate(version_list, 1):
        print(f"  版本{i}：{v['title']}")
    
    return version_list

# ==================== 生成单个版本脚本 ====================
def generate_single_script(version, idx, product_config, origin_script_file):
    print(f"[生成] 正在生成第{idx}版：{version['title']}")
    
    # 读取原始文案
    with open(origin_script_file, "r", encoding="utf-8") as f:
        origin_skeleton = f.read()
    
    prompt = f"""
【核心铁律（违反即不合格）】
1、100%保留原版文案的所有结构、句式、语气、段落顺序和口语化表达，骨架丝毫不改
2、只替换：场景、痛点、产品细节、人群适配内容，不删、不改、不增原文任何句式
3、全程使用{product_config.PRODUCT_NAMES[0]}的固定参数，禁止编造任何产品信息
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
{origin_skeleton}

【固定产品卖点（仅参考，不要全部堆砌）】
{product_config.CORE_SELLING_POINTS}

【固定核心痛点（仅参考）】
{product_config.CORE_PAIN_POINTS}
"""
    
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    
    data = {
        "model": MODEL_NAME,
        "temperature": 0.3,
        "max_tokens": 3000,
        "messages": [{"role": "user", "content": prompt}]
    }
    
    try:
        response = requests.post(API_URL, headers=headers, json=data, timeout=300)
        response.raise_for_status()
        response_json = response.json()
        
        if "error" in response_json:
            raise Exception(f"API返回错误: {response_json.get('error', {}).get('message', '未知错误')}")
        
        if "choices" not in response_json or not response_json["choices"]:
            raise Exception(f"API返回格式错误: {response_json}")
        
        script_content = response_json["choices"][0]["message"]["content"]
    except requests.exceptions.RequestException as e:
        raise Exception(f"API请求失败(第{idx}版): {str(e)}")
    except Exception as e:
        raise Exception(f"处理第{idx}版脚本时出错: {str(e)}")
    
    # 追加写入最终文件
    file_exists = os.path.exists(FINAL_SCRIPTS_FILE)
    
    with open(FINAL_SCRIPTS_FILE, "a", encoding="utf-8") as f:
        if not file_exists:
            f.write(f"# {product_config.PRODUCT_NAMES[0]} 爆款脚本合集\n\n")
            f.write("自动生成时间：" + time.strftime("%Y-%m-%d %H:%M:%S") + "\n\n---\n\n")
        
        f.write(f"## {version['title']}\n\n")
        f.write(f"**前3秒钩子**：{version['hook']}\n\n")
        f.write(script_content)
        f.write("\n\n---\n\n")
    
    print(f"[完成] 第{idx}版脚本已保存到：{FINAL_SCRIPTS_FILE}")

# ==================== 主程序 ====================
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='抖音短视频脚本生成工具（支持多产品）')
    parser.add_argument('--product', type=str, default="7901", choices=["7901", "7902"],
                        help='产品ID：7901=全屋蒸汽清洁机，7902=手套蒸汽清洁机（默认：7901）')
    parser.add_argument('--origin', type=str,
                        help='原始文案文件路径（默认：config/original_script.txt）')
    parser.add_argument('--step', type=int, choices=[1, 2], help='执行步骤：1=生成版本列表，2=生成指定版本脚本')
    parser.add_argument('--version', type=int, help='版本号（配合--step 2使用）')
    parser.add_argument('--list', action='store_true', help='列出已生成的版本列表')
    
    args = parser.parse_args()
    
    try:
        # 加载产品配置
        product_config = load_product_config(args.product)
        print(f">>> 已加载产品配置：{product_config.PRODUCT_NAMES[0]}\n")
        
        # 确定原始文案路径
        if args.origin:
            origin_script_file = args.origin
        else:
            origin_script_file = os.path.join(CONFIG_DIR, "original_script.txt")
        
        if not os.path.exists(origin_script_file):
            raise FileNotFoundError(f"原始文案文件不存在: {origin_script_file}")
        
        # 确保输出目录存在
        os.makedirs(os.path.dirname(VERSION_LIST_FILE), exist_ok=True)
        os.makedirs(os.path.dirname(FINAL_SCRIPTS_FILE), exist_ok=True)
        
        # 检查API_KEY是否配置
        if API_KEY == "你的豆包API密钥" or not API_KEY:
            raise ValueError("请先在配置中替换API_KEY为你的豆包API密钥！")
        
        # 列出版本
        if args.list:
            if os.path.exists(VERSION_LIST_FILE):
                with open(VERSION_LIST_FILE, "r", encoding="utf-8") as f:
                    content = f.read()
                print(content)
            else:
                print("版本列表文件不存在，请先运行 --step 1")
            sys.exit(0)
        
        # 第一步：生成版本列表
        if args.step == 1:
            generate_version_list(product_config, origin_script_file)
            print("\n>>> 版本列表生成完成！")
            print("请查看版本列表，然后运行: python workflow.py --product", args.product, "--step 2 --version <版本号>")
            
        # 第二步：生成指定版本
        elif args.step == 2:
            if not args.version:
                raise ValueError("使用 --step 2 时必须指定 --version <版本号>")
            
            if not os.path.exists(VERSION_LIST_FILE):
                raise FileNotFoundError("版本列表文件不存在，请先运行 --step 1")
            
            spec = importlib.util.spec_from_file_location("version_list", VERSION_LIST_FILE)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            version_list = module.VERSION_LIST
            
            if args.version < 1 or args.version > len(version_list):
                raise ValueError(f"版本号必须在 1-{len(version_list)} 之间")
            
            selected_version = version_list[args.version - 1]
            generate_single_script(selected_version, args.version, product_config, origin_script_file)
            
            print(f"\n>>> 第{args.version}版脚本生成完成！")
            print(f"文件: {FINAL_SCRIPTS_FILE}")
            
        # 无参数：显示帮助
        else:
            print(">>> 抖音短视频脚本生成工具（多产品支持）")
            print(f"\n当前产品: {product_config.PRODUCT_NAMES[0]}")
            print("\n使用方式：")
            print("  1. 生成版本列表：python workflow.py --product 7901 --step 1")
            print("  2. 查看版本列表：python workflow.py --list")
            print("  3. 生成指定版本：python workflow.py --product 7901 --step 2 --version <版本号>")
            print("\n参数说明：")
            print("  --product 7901/7902  选择产品（默认7901）")
            print("  --origin <文件路径>   指定原始文案文件")
            print("\n示例：")
            print("  python workflow.py --product 7901 --step 1")
            print("  python workflow.py --product 7901 --step 2 --version 3")
            print("  python workflow.py --product 7902 --origin config/custom_script.txt --step 1")
            
    except FileNotFoundError as e:
        print(f"\n[错误] 文件错误: {str(e)}")
        sys.exit(1)
    except ValueError as e:
        print(f"\n[错误] 配置错误: {str(e)}")
        sys.exit(1)
    except Exception as e:
        print(f"\n[错误] 运行出错: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
