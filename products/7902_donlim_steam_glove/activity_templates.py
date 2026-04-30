# -*- coding: utf-8 -*-
"""
东菱手套蒸汽清洁机 - 活动模板库
"""

# 复用7901的模板结构
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from script_generator.products.7901_donlim_whole_house.activity_templates import (
        ACTIVITY_TEMPLATES, get_template, get_all_activities, 
        get_activity_choices, generate_promotion_section
    )
except ImportError:
    # 内联定义（避免循环导入）
    ACTIVITY_TEMPLATES = {
        "日常": {
            "name": "限时特惠",
            "season": "全年",
            "promotion_copy": "限时特惠",
            "price_copy": "今日特惠价",
            "scarcity_copy": "活动随时可能结束",
            "bundle_copy": "今日下单额外赠送",
            "cta_copy": "喜欢的朋友赶紧下单",
            "example_lines": [
                "今天东菱给大家送福利，",
                "专门拿出了一批特价机，",
                "价格已经打到了最低，",
                "再给你拍一发八，"
            ]
        }
    }
    
    def get_template(activity_key: str = "日常") -> dict:
        return ACTIVITY_TEMPLATES.get(activity_key, ACTIVITY_TEMPLATES["日常"])
    
    def get_all_activities() -> list:
        return list(ACTIVITY_TEMPLATES.keys())
    
    def get_activity_choices() -> list:
        return [{"key": k, "name": v["name"], "description": v.get("promotion_copy", "")} 
                for k, v in ACTIVITY_TEMPLATES.items()]
    
    def generate_promotion_section(activity_key: str = "日常") -> str:
        template = get_template(activity_key)
        return "".join(template.get("example_lines", []))


__all__ = ['ACTIVITY_TEMPLATES', 'get_template', 'get_all_activities', 
           'get_activity_choices', 'generate_promotion_section']
