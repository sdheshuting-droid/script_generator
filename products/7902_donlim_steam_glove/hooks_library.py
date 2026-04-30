# -*- coding: utf-8 -*-
"""
东菱手套蒸汽清洁机 - 爆款钩子库
"""

import json
import os

INITIAL_HOOKS = [
    {
        "hook": "这手套居然会喷蒸汽！戴上一擦，污渍全没了！",
        "audience": "精致居家女性",
        "scene": "厨房清洁",
        "emotion": "猎奇",
        "scores": {"impact": 9, "audience_match": 8, "scene_match": 9},
        "total_score": 8.75,
        "feedback": "新奇产品形式引发好奇，场景代入感强"
    },
    {
        "hook": "厨房重油污用它一擦就干净，手套设计太实用了！",
        "audience": "精致居家女性",
        "scene": "厨房重油污清洁",
        "emotion": "实用",
        "scores": {"impact": 8, "audience_match": 9, "scene_match": 9},
        "total_score": 8.65,
        "feedback": "直接展示产品卖点，人群场景匹配"
    },
    {
        "hook": "窗户死角怎么擦都擦不干净？用它轻松搞定！",
        "audience": "细节清洁需求者",
        "scene": "玻璃死角清洁",
        "emotion": "焦虑",
        "scores": {"impact": 8, "audience_match": 8, "scene_match": 8},
        "total_score": 8.0,
        "feedback": "精准痛点，解决方案明确"
    },
    {
        "hook": "洗抹布洗到手脱皮！这个全程不脏手，太舒服了！",
        "audience": "快节奏上班族",
        "scene": "日常清洁",
        "emotion": "吐槽",
        "scores": {"impact": 8, "audience_match": 9, "scene_match": 7},
        "total_score": 8.15,
        "feedback": "痛点共鸣强，不脏手卖点突出"
    }
]


def get_initial_hooks() -> list:
    return INITIAL_HOOKS


def get_hooks_library_path(product_folder: str) -> str:
    return os.path.join(product_folder, "hooks_library.json")
