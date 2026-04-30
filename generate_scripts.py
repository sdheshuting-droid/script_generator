# -*- coding: utf-8 -*-
"""
批量生成仿写脚本主程序
"""
import os
import sys
import json
import time
import requests
from datetime import datetime

# Add script_generator to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# ==================== LLM 调用 ====================
API_KEY = "0b831e0f-e0b2-43ac-ae06-776136a2c1ef"
API_URL = "https://ark.cn-beijing.volces.com/api/v3/chat/completions"
MODEL = "doubao-seed-2-0-lite-260215"

def call_llm(prompt, temperature=0.7, max_tokens=2000):
    """调用火山引擎LLM"""
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": temperature,
        "max_tokens": max_tokens
    }
    resp = requests.post(API_URL, headers=headers, json=payload, timeout=60)
    resp.raise_for_status()
    data = resp.json()
    return data["choices"][0]["message"]["content"]

# ==================== 骨架解析 Prompt ====================
ORIGINAL_SCRIPT = """下周再来就不送搅拌器和樱花勺啦
本来是冲着厚谷冻干送的打泡器去的，没想到他们家这个冻干咖啡真的好喝到离谱，一年只送一次，错过伤心一年
终于等到厚谷的打泡器搞活动了，两位数就能到手两罐装200克的冻干黑咖啡，还送你电动打泡器、樱花勺和玻璃杯。咖啡爱好者都知道云南小粒咖啡豆的含金量吧
每次飞云南都要排队买的厚谷咖啡终于来线上卖了，27年9月份才到期，现在就当临期卖，之前一瓶的价格现在直接到手两大瓶，还要再送你电动搅拌器、翻口玻璃杯和樱花勺，简直不要太划算。一勺冻干咖啡 一勺水，再用这个送的电动打发器放进杯底开始打发，先一档再三档，十几秒就能打出这种绵密细腻的咖啡奶油质地，这样做出来的咖啡油脂更丰厚，口感也会更加的香醇
浓而不苦，回味还带着榛子和可可的香气。用速溶咖啡的价格喝高品质咖啡，咖啡爱好者闭眼冲"""

SKELETON_PARSE_PROMPT = f"""你是专业的短视频脚本骨架分析专家。请分析以下原始文案，提取其骨架结构用于仿写。

原始文案：
---
{ORIGINAL_SCRIPT}
---

请返回JSON格式的骨架解析：
```json
{{
    "total_paragraphs": 段落总数,
    "modules": [
        {{
            "index": 序号,
            "type": "模块类型(hook|pain_point|product_intro|feature_demo|promotion|cta|story|narrative|comparison|authority)",
            "raw_text": "原始文本",
            "key_elements": {{
                "has_time_comparison": 是否包含时间对比,
                "has_pain_point": 是否包含痛点描述,
                "has_product_info": 是否包含产品信息,
                "has_promotion": 是否包含促销信息,
                "has_cta": 是否包含行动号召,
                "style": "语气风格"
            }},
            "must_preserve": "仿写时必须保留的核心句式或关键词",
            "can_replace": ["可替换元素列表"]
        }}
    ],
    "skeleton_summary": "骨架整体总结",
    "must_preserve_patterns": ["必须保留的句式模式列表"],
    "writing_techniques": ["使用的写作技巧列表"]
}}
```

只返回JSON，不要有其他文字。"""

# ==================== 仿写脚本生成 Prompt ====================
SCRIPT_GENERATION_PROMPT = """你是短视频带货文案专家，擅长将咖啡脚本的骨架结构迁移到其他产品。

## 咖啡脚本骨架（必须100%遵循）
```
段落1（钩子/紧迫感）: "下周再来就不送XX啦"
段落2（反转种草）: "本来是冲着A去的，没想到B更XX"
段落3（活动福利详述）: "终于等到XX搞活动了，XX价格到手XX，还送XX" + 专业背书
段落4（稀缺性+性价比+使用演示）: "之前XX价格现在直接XX，再送XX" + "一X一X，再用XX，X秒就能XX"操作步骤
段落5（品质金句+CTA）: "XX而不XX，用XX的价格XX品质，XX闭眼冲"
```

## 写作铁律（必须全部遵守）
1. 100%保留骨架的6个段落结构和段落顺序
2. 只替换：产品名、场景、痛点、卖点、赠品、价格话术
3. 开场必须保留"下周再来就不送XX啦"的紧迫感赠品悬念句式
4. 必须保留"本来是冲着A去的，没想到B更XX"反转句式
5. 使用演示段落必须保留"一X一X，再用XX，X秒就能XX"操作步骤句式
6. 结尾必须保留"XX而不XX，用XX的价格XX品质，XX闭眼冲"品质金句句式
7. 禁止编造产品参数，只使用给定参数
8. 促销话术简洁有力，只选1-2个核心卖点
9. 每段都是完整句子，不要用省略号，不要分段过碎
10. 文案要有画面感和真实使用场景

## 产品信息（7901 东菱全屋蒸汽清洁机）
- 核心参数：170℃高压高温饱和蒸汽，15000Pa大吸力，喷刷抽吸一体设计，7款+可替换刷头，99.99%除菌除螨率，可套接加长杆，60℃热水溶污模式，低温布艺模式，一键开机，一键自清洁，一键自动收线
- 品牌：东菱30年国货高端品牌
- 赠品：全套专用清洁刷头、加长杆配件、专用清洁液、全套清洁耗材
- 价格话术："专属立减福利，到手价仅一字开头"、"工厂限量，错过再等一年"
- 严禁出现具体价格数字，只能用"一字开头、地板价、冰点价"

## 场景方向：{direction}

## 生成要求
基于上述骨架和产品信息，为"东菱全屋蒸汽清洁机"生成1个方向的仿写脚本。
只返回脚本文案本身，不要任何说明，每段用换行分隔。

脚本文案：
"""

SCRIPT_GENERATION_PROMPT_7902 = """你是短视频带货文案专家，擅长将咖啡脚本的骨架结构迁移到其他产品。

## 咖啡脚本骨架（必须100%遵循）
```
段落1（钩子/紧迫感）: "下周再来就不送XX啦"
段落2（反转种草）: "本来是冲着A去的，没想到B更XX"
段落3（活动福利详述）: "终于等到XX搞活动了，XX价格到手XX，还送XX" + 专业背书
段落4（稀缺性+性价比+使用演示）: "之前XX价格现在直接XX，再送XX" + "一X一X，再用XX，X秒就能XX"操作步骤
段落5（品质金句+CTA）: "XX而不XX，用XX的价格XX品质，XX闭眼冲"
```

## 写作铁律（必须全部遵守）
1. 100%保留骨架的6个段落结构和段落顺序
2. 只替换：产品名、场景、痛点、卖点、赠品、价格话术
3. 开场必须保留"下周再来就不送XX啦"的紧迫感赠品悬念句式
4. 必须保留"本来是冲着A去的，没想到B更XX"反转句式
5. 使用演示段落必须保留"一X一X，再用XX，X秒就能XX"操作步骤句式
6. 结尾必须保留"XX而不XX，用XX的价格XX品质，XX闭眼冲"品质金句句式
7. 禁止编造产品参数，只使用给定参数
8. 促销话术简洁有力，只选1-2个核心卖点
9. 每段都是完整句子，不要用省略号，不要分段过碎
10. 文案要有画面感和真实使用场景

## 产品信息（7902 东菱手套蒸汽清洁机）
- 核心参数：140℃高温饱和蒸汽，300千帕强劲蒸汽压力，手套式清洁设计，三重防烫隔热，8款可替换刷头（圆头刷/弯嘴喷嘴头/手套刷/布套刷/玻璃刷/缝隙刷/铲刀刮/直喷嘴），99.99%除菌除螨率，20秒快速出蒸汽，1L可拆卸水箱，可搭配一次性洗脸巾/抹布
- 品牌：东菱国货大品牌
- 赠品：全套8款可替换专用清洁刷头、一次性清洁抹布、专用清洁耗材
- 价格话术："专属直降福利，到手价仅三字开头"、"工厂限量，错过再等一年"
- 严禁出现具体价格数字，只能用"三字开头、地板价、冰点价"

## 场景方向：{direction}

## 生成要求
基于上述骨架和产品信息，为"东菱手套蒸汽清洁机"生成1个方向的仿写脚本。
只返回脚本文案本身，不要任何说明，每段用换行分隔。

脚本文案：
"""

# ==================== 版本配置 ====================
DIRECTIONS_7901 = [
    {
        "name": "展会活动方向",
        "direction": "线下展会/商超促销场景，强调展会专属福利赠品，工厂限量，错过再等一年，现场逼单氛围"
    },
    {
        "name": "厨房重油污场景",
        "direction": "厨房重油污场景，强调170℃高温蒸汽+15000Pa大吸力瞬间瓦解陈年油垢，搭配加长杆免弯腰，适合精致妈妈和资深中产"
    },
    {
        "name": "布艺除菌除螨场景",
        "direction": "布艺软装除菌除螨场景，强调高温蒸汽深层渗透纤维，沙发床垫窗帘免拆洗，低温模式保护高端面料，适合母婴有宠家庭"
    },
    {
        "name": "全屋缝隙死角场景",
        "direction": "全屋缝隙死角清洁，强调7款专用刷头全覆盖各类缝隙，瓷砖美缝/墙角/冰箱胶条，配合加长杆高处也轻松"
    },
    {
        "name": "玻璃卫浴清洁场景",
        "direction": "玻璃卫浴清洁，强调喷刷抽吸一体设计清洁后不留水痕，高温蒸汽除霉斑，玻璃光亮如新，适合品质生活人群"
    }
]

DIRECTIONS_7902 = [
    {
        "name": "展会活动方向",
        "direction": "线下展会/商超促销场景，强调展会专属赠品福利，8款全套刷头免费送，工厂直发地板价，现场逼单"
    },
    {
        "name": "厨房重油污场景",
        "direction": "厨房重油污精细清洁，强调140℃高温+300千帕蒸汽压力瓦解灶台油烟机油垢，手套刷灵活操作，边角缝隙无死角"
    },
    {
        "name": "全屋缝隙死角场景",
        "direction": "全屋缝隙死角清洁，强调8款精细刷头覆盖瓷砖美缝/门窗轨道/冰箱胶条，手套式设计灵活操作，深入各种犄角旮旯"
    },
    {
        "name": "玻璃卫浴清洁场景",
        "direction": "玻璃卫浴无痕清洁，强调玻璃刷专用设计融污刮污一步到位，浴室胶条霉斑水垢一喷即净，不留水痕无划痕"
    },
    {
        "name": "布艺除菌除螨场景",
        "direction": "布艺软装除菌除螨，强调高温蒸汽清洁同步消杀，沙发床垫窗帘高温SPA，去除螨虫细菌异味，适合母婴宠物家庭"
    }
]

# ==================== 合规检查 ====================
def check_compliance(text):
    """简单合规检查"""
    violations = []
    fixed = text
    
    # 绝对化用语
    forbidden = ["最好", "最佳", "最优", "最便宜", "最有效", "最快", "第一", "唯一", "顶级",
                 "国家级", "世界级", "绝对", "永远", "永恒", "治疗", "治愈", "原装进口",
                 "全网最低", "全网最便宜"]
    
    for word in forbidden:
        if word in fixed:
            violations.append({"word": word, "reason": "禁用词"})
            fixed = fixed.replace(word, "优质")  # 简单替换
    
    return {
        "passed": len(violations) == 0,
        "violations": violations,
        "fixed_text": fixed if violations else text
    }

# ==================== 骨架检查 ====================
def check_skeleton(text):
    """检查骨架关键句式是否保留"""
    issues = []
    
    # 检查1：开场紧迫感
    if "下周再来就不送" not in text:
        issues.append("缺少'下周再来就不送XX啦'开场句式")
    
    # 检查2：反转种草
    if "本来是冲着" not in text or "没想到" not in text:
        issues.append("缺少'本来是冲着A去的，没想到B'反转句式")
    
    # 检查3：操作演示
    if "一" not in text or ("再用" not in text and "用它" not in text) or "秒" not in text:
        issues.append("缺少'一X一X，再用XX，X秒就能XX'操作步骤句式")
    
    # 检查4：品质金句+CTA
    if "而不" not in text or "闭眼" not in text:
        issues.append("缺少'XX而不XX，XX闭眼冲'品质金句句式")
    
    return {
        "passed": len(issues) == 0,
        "issues": issues
    }

# ==================== 主程序 ====================
def main():
    print("=" * 60)
    print("开始批量生成仿写脚本")
    print("=" * 60)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = f"./script_generator/history/{timestamp}"
    os.makedirs(output_dir, exist_ok=True)
    print(f"输出目录: {output_dir}")
    
    all_scripts = []
    version_list = []
    
    # Step 1: 解析骨架
    print("\n[Step 1] 解析咖啡脚本骨架...")
    try:
        skeleton_raw = call_llm(SKELETON_PARSE_PROMPT)
        # 提取JSON
        import re
        json_match = re.search(r'\{[\s\S]*\}', skeleton_raw)
        if json_match:
            skeleton = json.loads(json_match.group())
            print(f"骨架解析完成: {skeleton.get('total_paragraphs', '?')}个段落")
        else:
            print("骨架解析失败，使用默认骨架")
            skeleton = None
    except Exception as e:
        print(f"骨架解析出错: {e}")
        skeleton = None
    
    # Step 2: 生成7901脚本
    print("\n[Step 2] 生成7901五个版本...")
    for i, dir_cfg in enumerate(DIRECTIONS_7901):
        print(f"\n  [{i+1}/5] {dir_cfg['name']}...")
        prompt = SCRIPT_GENERATION_PROMPT.format(direction=dir_cfg['direction'])
        try:
            script = call_llm(prompt, temperature=0.8, max_tokens=1500)
            
            # 清理脚本（移除可能的JSON包裹）
            if script.startswith("```"):
                lines = script.split('\n')
                script = '\n'.join(lines[1:-1] if lines[-1] == '```' else lines[1:])
            
            # 合规检查
            compliance = check_compliance(script)
            if not compliance['passed']:
                print(f"    合规问题: {[v['word'] for v in compliance['violations']]}")
                script = compliance['fixed_text']
            
            # 骨架检查
            skeleton_check = check_skeleton(script)
            if not skeleton_check['passed']:
                print(f"    骨架问题: {skeleton_check['issues']}")
            
            version_entry = {
                "product_id": "7901",
                "product_name": "东菱全屋蒸汽清洁机",
                "direction": dir_cfg['name'],
                "direction_description": dir_cfg['direction'],
                "version_index": i + 1,
                "skeleton_passed": skeleton_check['passed'],
                "compliance_passed": compliance['passed'],
                "script": script
            }
            version_list.append(version_entry)
            all_scripts.append({
                "product_id": "7901",
                "product_name": "东菱全屋蒸汽清洁机",
                "direction": dir_cfg['name'],
                "version_index": i + 1,
                "script": script
            })
            
            print(f"    生成完成，骨架通过: {skeleton_check['passed']}")
            time.sleep(1)
            
        except Exception as e:
            print(f"    生成失败: {e}")
            version_list.append({
                "product_id": "7901",
                "product_name": "东菱全屋蒸汽清洁机",
                "direction": dir_cfg['name'],
                "version_index": i + 1,
                "error": str(e)
            })
    
    # Step 3: 生成7902脚本
    print("\n[Step 3] 生成7902五个版本...")
    for i, dir_cfg in enumerate(DIRECTIONS_7902):
        print(f"\n  [{i+1}/5] {dir_cfg['name']}...")
        prompt = SCRIPT_GENERATION_PROMPT_7902.format(direction=dir_cfg['direction'])
        try:
            script = call_llm(prompt, temperature=0.8, max_tokens=1500)
            
            # 清理脚本
            if script.startswith("```"):
                lines = script.split('\n')
                script = '\n'.join(lines[1:-1] if lines[-1] == '```' else lines[1:])
            
            # 合规检查
            compliance = check_compliance(script)
            if not compliance['passed']:
                print(f"    合规问题: {[v['word'] for v in compliance['violations']]}")
                script = compliance['fixed_text']
            
            # 骨架检查
            skeleton_check = check_skeleton(script)
            if not skeleton_check['passed']:
                print(f"    骨架问题: {skeleton_check['issues']}")
            
            version_entry = {
                "product_id": "7902",
                "product_name": "东菱手套蒸汽清洁机",
                "direction": dir_cfg['name'],
                "direction_description": dir_cfg['direction'],
                "version_index": i + 1,
                "skeleton_passed": skeleton_check['passed'],
                "compliance_passed": compliance['passed'],
                "script": script
            }
            version_list.append(version_entry)
            all_scripts.append({
                "product_id": "7902",
                "product_name": "东菱手套蒸汽清洁机",
                "direction": dir_cfg['name'],
                "version_index": i + 1,
                "script": script
            })
            
            print(f"    生成完成，骨架通过: {skeleton_check['passed']}")
            time.sleep(1)
            
        except Exception as e:
            print(f"    生成失败: {e}")
            version_list.append({
                "product_id": "7902",
                "product_name": "东菱手套蒸汽清洁机",
                "direction": dir_cfg['name'],
                "version_index": i + 1,
                "error": str(e)
            })
    
    # Step 4: 保存结果
    print("\n[Step 4] 保存结果...")
    
    # version_list.json
    with open(os.path.join(output_dir, "version_list.json"), "w", encoding="utf-8") as f:
        json.dump(version_list, f, ensure_ascii=False, indent=2)
    
    # all_scripts.md
    md_content = "# 东菱蒸汽清洁机仿写脚本集\n\n"
    md_content += f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
    md_content += "---\n\n"
    
    for item in all_scripts:
        md_content += f"## {item['product_id']} - {item['product_name']} | 方向{item['version_index']}: {item['direction']}\n\n"
        md_content += f"```\n{item['script']}\n```\n\n"
        md_content += "---\n\n"
    
    with open(os.path.join(output_dir, "all_scripts.md"), "w", encoding="utf-8") as f:
        f.write(md_content)
    
    # summary.json
    skeleton_passed = sum(1 for v in version_list if v.get("skeleton_passed", False))
    compliance_passed = sum(1 for v in version_list if v.get("compliance_passed", False))
    
    summary = {
        "timestamp": timestamp,
        "output_dir": output_dir,
        "total_scripts": len(all_scripts),
        "7901_scripts": 5,
        "7902_scripts": 5,
        "skeleton_passed_count": skeleton_passed,
        "compliance_passed_count": compliance_passed,
        "versions": [
            {
                "product_id": v["product_id"],
                "product_name": v["product_name"],
                "direction": v["direction"],
                "version_index": v["version_index"],
                "skeleton_passed": v.get("skeleton_passed"),
                "compliance_passed": v.get("compliance_passed")
            }
            for v in version_list
        ]
    }
    
    with open(os.path.join(output_dir, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    
    print(f"\n保存完成: {output_dir}")
    print(f"骨架通过: {skeleton_passed}/10")
    print(f"合规通过: {compliance_passed}/10")
    
    return output_dir, all_scripts

if __name__ == "__main__":
    output_dir, all_scripts = main()
