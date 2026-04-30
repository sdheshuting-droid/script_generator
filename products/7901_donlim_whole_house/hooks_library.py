# -*- coding: utf-8 -*-
"""
东菱全屋蒸汽清洁机 - 爆款钩子库
存储历史生成的高分钩子
每次生成新钩子自动评分并存入
"""

import json
import os

# 初始钩子库（预设一些经过验证的爆款钩子）
INITIAL_HOOKS = [
    {
        "hook": "二十年前大扫除全家累到瘫，现在1台机器就搞定！",
        "audience": "中年主妇",
        "scene": "年终全屋大扫除",
        "emotion": "怀旧感慨",
        "scores": {"impact": 9, "audience_match": 9, "scene_match": 9},
        "total_score": 9.0,
        "feedback": "时间对比强烈，戳中痛点，人群场景匹配度高"
    },
    {
        "hook": "灶台缝里的黑油垢刮都刮不掉？越擦越脏太闹心！",
        "audience": "精致居家女性",
        "scene": "厨房重油污清洁",
        "emotion": "焦虑",
        "scores": {"impact": 8, "audience_match": 9, "scene_match": 8},
        "total_score": 8.35,
        "feedback": "精准戳中痛点，画面感强"
    },
    {
        "hook": "养宠家庭那股味儿根本洗不掉！谁懂啊！",
        "audience": "养宠家庭",
        "scene": "母婴/宠物清洁",
        "emotion": "吐槽",
        "scores": {"impact": 8, "audience_match": 9, "scene_match": 8},
        "total_score": 8.35,
        "feedback": "共鸣感强，精准人群定位"
    },
    {
        "hook": "开荒保洁的残留胶印刮得手都破了还清不掉！",
        "audience": "新房装修人群",
        "scene": "开荒保洁",
        "emotion": "崩溃",
        "scores": {"impact": 8, "audience_match": 9, "scene_match": 9},
        "total_score": 8.65,
        "feedback": "场景还原度高，情绪到位"
    },
    {
        "hook": "今天展会专属直降500！仅限现场下单！",
        "audience": "线下展会逛展人群",
        "scene": "线下展会促销",
        "emotion": "紧迫",
        "scores": {"impact": 9, "audience_match": 8, "scene_match": 9},
        "total_score": 8.75,
        "feedback": "紧迫感强，促销钩子典范"
    },
    {
        "hook": "宝宝天天摸沙发，高温蒸完我终于放心了！",
        "audience": "精致宝妈",
        "scene": "布艺软装除菌",
        "emotion": "安心",
        "scores": {"impact": 7, "audience_match": 9, "scene_match": 8},
        "total_score": 8.0,
        "feedback": "母婴人群安全感诉求精准"
    },
    {
        "hook": "别等污渍堆成块再擦！这样清洁每天只花5分钟！",
        "audience": "懒人清洁群体",
        "scene": "日常随手清洁",
        "emotion": "科普",
        "scores": {"impact": 7, "audience_match": 8, "scene_match": 7},
        "total_score": 7.35,
        "feedback": "懒人痛点准确，实用性强"
    },
    {
        "hook": "退租清洁这么做，房东不仅全额退押金还夸我干净！",
        "audience": "租房人群",
        "scene": "租房退租清洁",
        "emotion": "猎奇",
        "scores": {"impact": 8, "audience_match": 9, "scene_match": 9},
        "total_score": 8.65,
        "feedback": "利益点明确，租房人群必看"
    },
    {
        "hook": "浴室黑霉斑擦了又长！花了几百块除霉都没用！",
        "audience": "家庭主理人",
        "scene": "卫浴除霉",
        "emotion": "气愤",
        "scores": {"impact": 8, "audience_match": 9, "scene_match": 8},
        "total_score": 8.35,
        "feedback": "愤怒情绪带动共鸣，戳中反复复发痛点"
    },
    {
        "hook": "为什么精致白领家的玻璃永远看不见水痕？",
        "audience": "新锐白领",
        "scene": "玻璃镜面清洁",
        "emotion": "轻奢",
        "scores": {"impact": 8, "audience_match": 8, "scene_match": 8},
        "total_score": 8.0,
        "feedback": "引发好奇，轻奢人设定位准确"
    }
]


def get_initial_hooks() -> list:
    """获取初始钩子库"""
    return INITIAL_HOOKS


def get_hooks_library_path(product_folder: str) -> str:
    """获取钩子库文件路径"""
    return os.path.join(product_folder, "hooks_library.json")
