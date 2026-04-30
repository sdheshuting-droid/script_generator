# -*- coding: utf-8 -*-
"""
人群-卖点智能映射表
定义每种人群最关心的2-3个核心卖点
生成脚本时自动优先展示对应人群最关心的卖点
"""

# ==================== 人群-卖点映射表 ====================
# 格式：人群名称 -> [卖点索引列表，对应 CORE_SELLING_POINTS 中的顺序]

AUDIENCE_SELLING_MAP = {
    # 7901 东菱全屋蒸汽清洁机 人群映射
    "7901": {
        "中年主妇": {
            "description": "承担家庭清洁主力，时间紧张，追求高效省力",
            "top_selling_indices": [0, 4, 3],  # 加长杆、一键自清洁、一机多用
            "key_pain_points": ["弯腰驼背累", "工具太多收纳麻烦", "顽固污渍难清洁"]
        },
        "精致居家女性": {
            "description": "注重居家品质，对清洁效果要求高，追求精致生活",
            "top_selling_indices": [1, 2, 5],  # 喷刷抽吸一体化、170℃蒸汽、一键收线
            "key_pain_points": ["清洁效果不理想", "高端面料怕损伤", "收纳占空间"]
        },
        "精致宝妈": {
            "description": "关注宝宝健康，对除菌除螨有需求，注重安全",
            "top_selling_indices": [2, 3, 7],  # 170℃蒸汽除菌、一机多用、纯物理清洁
            "key_pain_points": ["螨虫细菌担忧", "化学清洁剂不安全", "宝宝用品清洁麻烦"]
        },
        "养宠家庭": {
            "description": "宠物毛发异味困扰，需要高温消杀",
            "top_selling_indices": [2, 3, 7],  # 高温除菌、一机多用、纯物理
            "key_pain_points": ["异味难去除", "细菌螨虫隐患", "宠物用品难清洁"]
        },
        "新锐白领": {
            "description": "时间宝贵，追求效率，接受高科技产品",
            "top_selling_indices": [3, 5, 6],  # 一机多用、一键收线、多档模式
            "key_pain_points": ["没时间做家务", "工具太多太杂", "操作要简单"]
        },
        "懒人清洁群体": {
            "description": "能不动手就不动手，追求省事方便",
            "top_selling_indices": [4, 5, 3],  # 一键自清洁、一键收线、一机多用
            "key_pain_points": ["清洁太麻烦", "工具难操作", "收纳米麻烦"]
        },
        "租房人群": {
            "description": "租房退租需要深度清洁，空间有限追求便携",
            "top_selling_indices": [5, 3, 6],  # 一键收线、一机多用、多档模式
            "key_pain_points": ["退租清洁压力大", "工具占空间", "临时需要深度清洁"]
        },
        "新房装修/开荒人群": {
            "description": "新房开荒保洁，胶渍油漆等特殊污渍",
            "top_selling_indices": [1, 2, 3],  # 高温高压清洁、一机多用、170℃蒸汽
            "key_pain_points": ["装修残留难清理", "胶渍固化污渍", "开荒太费力"]
        },
        "家庭主理人": {
            "description": "负责家庭日常管理，关注整体解决方案",
            "top_selling_indices": [0, 3, 8],  # 加长杆、一机多用、配件齐全
            "key_pain_points": ["全屋清洁太耗时", "工具需要不断升级", "配件要额外买"]
        },
        "中老年居家群体": {
            "description": "年纪大了腰腿不便，需要省力工具",
            "top_selling_indices": [0, 4, 5],  # 加长杆免弯腰、一键自清洁、一键收线
            "key_pain_points": ["弯腰扫地太累", "操作太复杂学不会", "记不住多种工具"]
        },
        "线下展会逛展人群": {
            "description": "有线下展示需求，关注促销力度",
            "top_selling_indices": [8, 9, 3],  # 配件齐全、30年国货品牌、一机多用
            "key_pain_points": ["展会需要演示效果", "要能展示多种功能", "品牌要靠谱"]
        }
    },
    
    # 7902 东菱手套蒸汽清洁机 人群映射
    "7902": {
        "精致居家女性": {
            "description": "注重细节清洁，对死角缝隙要求高",
            "top_selling_indices": [0, 1, 4],  # 手套式灵活设计、高温高压、玻璃刷
            "key_pain_points": ["死角清洁不到", "弯腰太累", "清洁不彻底"]
        },
        "新房业主": {
            "description": "新装修房屋，需要开荒清洁",
            "top_selling_indices": [1, 3, 5],  # 高温高压、300千帕压力、全套刷头
            "key_pain_points": ["装修残留难清理", "胶渍油漆清洁", "需要多种工具"]
        },
        "养宠家庭": {
            "description": "宠物带来的清洁挑战多",
            "top_selling_indices": [1, 2, 6],  # 高温高压除菌、99.99%除螨、多刷头
            "key_pain_points": ["异味细菌多", "宠物窝垫难清洁", "需要高温消杀"]
        },
        "母婴家庭": {
            "description": "宝宝健康优先，关注安全清洁",
            "top_selling_indices": [1, 2, 0],  # 纯物理清洁、除菌除螨、手套式不烫手
            "key_pain_points": ["化学清洁剂不安全", "宝宝用品要消毒", "清洁不能伤手"]
        },
        "洁癖用户": {
            "description": "对清洁要求极高，追求彻底干净",
            "top_selling_indices": [1, 3, 5],  # 高温高压、300千帕、全套8款刷头
            "key_pain_points": ["普通工具清洁不彻底", "死角缝隙清洁不到", "顽固污渍难处理"]
        },
        "快节奏上班族": {
            "description": "时间有限，需要高效清洁方案",
            "top_selling_indices": [0, 4, 7],  # 手套式灵活、20秒出蒸汽、直喷嘴高效
            "key_pain_points": ["没时间慢慢清洁", "清洁要省事", "工具要好拿好放"]
        },
        "细节清洁需求者": {
            "description": "对清洁有研究，关注刷头专业性",
            "top_selling_indices": [5, 6, 3],  # 全套8款精细刷头、各刷头专项功能、300千帕
            "key_pain_points": ["普通刷头不够专业", "不同污渍需要不同刷头", "想要专业级清洁"]
        }
    }
}


def get_audience_mapping(product_id: str, audience: str) -> dict:
    """
    获取指定人群的卖点映射
    
    Args:
        product_id: 产品ID (如 "7901", "7902")
        audience: 人群名称
        
    Returns:
        映射信息 {description, top_selling_indices, key_pain_points}
    """
    product_map = AUDIENCE_SELLING_MAP.get(product_id, {})
    return product_map.get(audience, {
        "description": "",
        "top_selling_indices": [],  # 返回空表示使用默认顺序
        "key_pain_points": []
    })


def get_priority_sellings(product_config, product_id: str, audience: str) -> list:
    """
    获取优先展示的卖点列表
    
    Args:
        product_config: 产品配置对象
        product_id: 产品ID
        audience: 人群名称
        
    Returns:
        优先展示的卖点列表
    """
    mapping = get_audience_mapping(product_id, audience)
    indices = mapping.get("top_selling_indices", [])
    
    if not indices:
        # 返回全部卖点（按默认顺序）
        return product_config.CORE_SELLING_POINTS
    
    # 按优先级返回
    sellings = []
    for idx in indices:
        if 0 <= idx < len(product_config.CORE_SELLING_POINTS):
            sellings.append(product_config.CORE_SELLING_POINTS[idx])
    
    return sellings


def get_audience_list(product_id: str) -> list:
    """获取指定产品支持的人群列表"""
    product_map = AUDIENCE_SELLING_MAP.get(product_id, {})
    return list(product_map.keys())


if __name__ == "__main__":
    # 测试代码
    print("7901 产品人群列表:", get_audience_list("7901"))
    print("\n中年主妇的卖点映射:", get_audience_mapping("7901", "中年主妇"))
