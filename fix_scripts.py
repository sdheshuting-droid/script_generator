# -*- coding: utf-8 -*-
"""
修复7902的三个缺少操作步骤句式的脚本
"""
import os
import json
import time
import requests
from datetime import datetime

API_KEY = "0b831e0f-e0b2-43ac-ae06-776136a2c1ef"
API_URL = "https://ark.cn-beijing.volces.com/api/v3/chat/completions"
MODEL = "doubao-seed-2-0-lite-260215"

FIX_PROMPT = """你是短视频带货文案专家，擅长将咖啡脚本的骨架结构迁移到其他产品。

## 咖啡脚本骨架（必须100%遵循）
段落1（钩子/紧迫感）: "下周再来就不送XX啦"
段落2（反转种草）: "本来是冲着A去的，没想到B更XX"
段落3（活动福利详述）: "终于等到XX搞活动了，XX价格到手XX，还送XX"
段落4（稀缺性+性价比+使用演示）: "之前XX价格现在直接XX，再送XX"
段落5（品质金句+CTA）: "XX而不XX，用XX的价格XX品质，XX闭眼冲"

## 关键：操作步骤句式（段落4的核心，必须完整包含）
咖啡脚本的操作步骤是：先用赠送的打泡器（第一步），再倒咖啡水（第二步），再用打泡器打发（第三步），十几秒就能打出奶油质地。

你的段落4必须包含完整的操作步骤句式：
"一X一X，再用XX，X秒就能XX"（三个动作步骤+时间+效果）

正确示例（用咖啡脚本）：
"一勺冻干咖啡 一勺水，再用这个送的电动打发器放进杯底开始打发，先一档再三档，十几秒就能打出这种绵密细腻的咖啡奶油质地"

## 写作铁律
1. 必须保留以上5个段落结构和顺序
2. 开场必须保留"下周再来就不送XX啦"
3. 必须保留"本来是冲着A去的，没想到B更XX"反转句式
4. 段落4必须包含完整操作步骤："一X一X，再用XX（工具），X秒就能XX（效果）"
5. 结尾必须保留"XX而不XX，用XX的价格XX品质，XX闭眼冲"品质金句
6. 禁止编造参数，只用给定参数
7. 价格话术只可用"三字开头、地板价、冰点价"

## 产品信息（7902 东菱手套蒸汽清洁机）
- 核心参数：140℃高温蒸汽，300千帕蒸汽压力，手套式设计，三重防烫，8款刷头（圆头刷/弯嘴喷嘴头/手套刷/布套刷/玻璃刷/缝隙刷/铲刀刮/直喷嘴），99.99%除菌除螨，20秒出蒸汽，1L水箱，可搭配一次性洗脸巾/抹布
- 品牌：东菱国货大品牌
- 赠品：全套8款刷头、一次性清洁抹布、专用清洁耗材
- 价格话术："专属直降，到手价仅三字开头"

## 场景方向：{direction}

重要提醒：段落4的操作步骤必须写成"一X一X，再用XX，X秒就能XX"的完整格式，三个步骤之间有逻辑顺序。

只返回脚本文案，每段用换行分隔：
"""

def call_llm_with_retry(prompt, retries=4, timeout=120):
    for attempt in range(retries):
        try:
            headers = {
                "Authorization": f"Bearer {API_KEY}",
                "Content-Type": "application/json"
            }
            payload = {
                "model": MODEL,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.8,
                "max_tokens": 1500
            }
            resp = requests.post(API_URL, headers=headers, json=payload, timeout=timeout)
            if resp.status_code == 429:
                wait_time = (attempt + 1) * 20
                print(f"    Rate limited, waiting {wait_time}s...")
                time.sleep(wait_time)
                continue
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"]
        except requests.exceptions.ReadTimeout:
            print(f"    Timeout, retry {attempt+1}/{retries}...")
            time.sleep(5)
            continue
    return None

def check_skeleton(text):
    issues = []
    if "下周再来就不送" not in text:
        issues.append("缺少开场句式")
    if "本来是冲着" not in text or "没想到" not in text:
        issues.append("缺少反转句式")
    # 严格检查：必须同时有"一"字、"再用"和"秒"
    has_操作步骤 = "一" in text and "再用" in text and "秒" in text
    if not has_操作步骤:
        issues.append("缺少完整操作步骤：一X一X，再用XX，X秒就能XX")
    if "而不" not in text or "闭眼" not in text:
        issues.append("缺少品质金句")
    return {"passed": len(issues) == 0, "issues": issues}

def check_compliance(text):
    violations = []
    fixed = text
    forbidden = ["最好", "最佳", "最优", "最便宜", "最有效", "最快", "第一", "唯一", "顶级",
                 "国家级", "世界级", "绝对", "永远", "永恒", "治疗", "治愈", "原装进口",
                 "全网最低", "全网最便宜"]
    for word in forbidden:
        if word in fixed:
            violations.append({"word": word})
            fixed = fixed.replace(word, "优质")
    return {"passed": len(violations) == 0, "violations": violations, "fixed_text": fixed if violations else text}

# 需要修复的脚本
FIX_LIST = [
    {
        "product_id": "7902", "version_index": 1, "name": "展会活动方向",
        "direction": "线下展会/商超促销场景，强调展会专属赠品福利，8款全套刷头免费送，工厂直发地板价，现场逼单"
    },
    {
        "product_id": "7902", "version_index": 3, "name": "全屋缝隙死角场景",
        "direction": "全屋缝隙死角清洁，强调8款精细刷头覆盖瓷砖美缝/门窗轨道/冰箱胶条，手套式设计灵活操作，深入各种犄角旮旯"
    },
    {
        "product_id": "7902", "version_index": 5, "name": "布艺除菌除螨场景",
        "direction": "布艺软装除菌除螨，强调高温蒸汽清洁同步消杀，沙发床垫窗帘高温SPA，去除螨虫细菌异味，适合母婴宠物家庭"
    },
]

output_dir = "./script_generator/history/20260429_091315"
version_list_path = os.path.join(output_dir, "version_list.json")
with open(version_list_path, "r", encoding="utf-8") as f:
    version_list = json.load(f)

for item in FIX_LIST:
    pid = item["product_id"]
    vid = item["version_index"]
    direction = item["direction"]
    
    print(f"\n修复: {pid}-{vid} {item['name']}...")
    
    prompt = FIX_PROMPT.format(direction=direction)
    script = call_llm_with_retry(prompt, retries=4, timeout=120)
    
    if script is None:
        print(f"    生成失败，已重试4次")
        continue
    
    # 清理
    lines = script.split('\n')
    clean_lines = [l for l in lines if not l.startswith("```") and l.strip()]
    script = '\n'.join(clean_lines)
    
    # 打印当前脚本供人工核对
    print(f"    生成内容:\n{script[:300]}")
    
    # 检查
    compliance = check_compliance(script)
    skeleton = check_skeleton(script)
    
    if not skeleton['passed']:
        print(f"    骨架问题: {skeleton['issues']}")
    else:
        print(f"    骨架通过 ✓")
    
    if not compliance['passed']:
        print(f"    合规: {[v['word'] for v in compliance['violations']]}")
        script = compliance['fixed_text']
    
    # 更新
    for entry in version_list:
        if entry.get("product_id") == pid and entry.get("version_index") == vid:
            entry["skeleton_passed"] = skeleton["passed"]
            entry["compliance_passed"] = compliance["passed"]
            entry["script"] = script
    
    time.sleep(15)

# 保存
with open(version_list_path, "w", encoding="utf-8") as f:
    json.dump(version_list, f, ensure_ascii=False, indent=2)

# 重新生成all_scripts.md
all_scripts = []
for v in version_list:
    if "script" in v:
        all_scripts.append({
            "product_id": v["product_id"],
            "product_name": v["product_name"],
            "direction": v["direction"],
            "version_index": v["version_index"],
            "script": v["script"]
        })

md_content = "# 东菱蒸汽清洁机仿写脚本集\n\n"
md_content += f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
md_content += "---\n\n"
for item in all_scripts:
    md_content += f"## {item['product_id']} - {item['product_name']} | 方向{item['version_index']}: {item['direction']}\n\n"
    md_content += f"```\n{item['script']}\n```\n\n"
    md_content += "---\n\n"

with open(os.path.join(output_dir, "all_scripts.md"), "w", encoding="utf-8") as f:
    f.write(md_content)

skeleton_passed = sum(1 for v in version_list if v.get("skeleton_passed", False))
compliance_passed = sum(1 for v in version_list if v.get("compliance_passed", False))
has_script = sum(1 for v in version_list if "script" in v)

summary = {
    "timestamp": "20260429_091315",
    "output_dir": output_dir,
    "total_scripts": len(all_scripts),
    "scripts_with_content": has_script,
    "skeleton_passed_count": skeleton_passed,
    "compliance_passed_count": compliance_passed
}
with open(os.path.join(output_dir, "summary.json"), "w", encoding="utf-8") as f:
    json.dump(summary, f, ensure_ascii=False, indent=2)

print(f"\n修复完成!")
print(f"骨架通过: {skeleton_passed}/10, 合规通过: {compliance_passed}/10")
print(f"有内容: {has_script}/10")
