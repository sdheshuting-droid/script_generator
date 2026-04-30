# -*- coding: utf-8 -*-
"""
东菱全屋蒸汽清洁机 - 违规词过滤库
产品特定的广告违规词和替换建议
"""

# 产品特定的违规词（覆盖默认词库中需要特别处理的词）
CUSTOM_VIOLATION_WORDS = {
    # 该产品适用的替换
    "苏泊尔": {
        "words": ["苏泊尔", "苏氏"],
        "replacement": "东菱",
        "reason": "竞品名称"
    }
}

# 额外需要检查的行业通用违规词（可追加）
EXTRA_WORDS = [
    # 可以在这里添加更多产品特定的违规词
]


def get_custom_words() -> dict:
    """获取自定义违规词库"""
    return CUSTOM_VIOLATION_WORDS


def get_extra_words() -> list:
    """获取额外需要检查的词"""
    return EXTRA_WORDS
