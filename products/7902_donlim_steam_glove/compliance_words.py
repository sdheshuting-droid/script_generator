# -*- coding: utf-8 -*-
"""
东菱手套蒸汽清洁机 - 违规词过滤库
"""

# 产品特定的违规词
CUSTOM_VIOLATION_WORDS = {
    # 该产品适用的替换
    "苏泊尔": {
        "words": ["苏泊尔", "苏氏"],
        "replacement": "东菱",
        "reason": "竞品名称"
    }
}

EXTRA_WORDS = []


def get_custom_words() -> dict:
    return CUSTOM_VIOLATION_WORDS


def get_extra_words() -> list:
    return EXTRA_WORDS
