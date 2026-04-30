# -*- coding: utf-8 -*-
"""
活动模板库
换活动时可替换促销话术
内置各类促销活动模板
"""

# ==================== 活动模板库 ====================
ACTIVITY_TEMPLATES = {
    # 618大促
    "618": {
        "name": "618大促",
        "season": "年中",
        "promotion_copy": "618提前购",
        "price_copy": "年中冰点价",
        "scarcity_copy": "库存告急，错过等半年",
        "bundle_copy": "限时满减+赠品",
        "cta_copy": "赶紧抢购，错过等一年",
        "example_lines": [
            "今天东菱为了迎接618大促，",
            "专门拿出了500台给大家送福利，",
            "价格直接打到了白菜价，",
            "再给你拍一发十五，"
        ]
    },
    
    # 双11
    "双11": {
        "name": "双11全球狂欢节",
        "season": "年末",
        "promotion_copy": "双11狂欢价",
        "price_copy": "全年最低价",
        "scarcity_copy": "双11专属库存，错过悔一年",
        "bundle_copy": "付定金立减+叠加优惠",
        "cta_copy": "现在下单最划算，快来抢购",
        "example_lines": [
            "今天东菱为了迎接双11，",
            "专门拿出了一批特价机给大家，",
            "同志直接给价格打到了谷底，",
            "再给你拍一发十，"
        ]
    },
    
    # 年货节
    "年货节": {
        "name": "年货节",
        "season": "年前",
        "promotion_copy": "年货节特惠",
        "price_copy": "年前最后一波福利",
        "scarcity_copy": "工厂年底清仓，库存有限",
        "bundle_copy": "新年套装+专属赠品",
        "cta_copy": "年前最后一次福利价，赶紧冲",
        "example_lines": [
            "今天东菱为了迎接年货节，",
            "特意拿出了一万台给大家送福利，",
            "年前最后一波特价，",
            "再给你拍一发九，"
        ]
    },
    
    # 年终大促
    "年终大促": {
        "name": "年终大促",
        "season": "年末",
        "promotion_copy": "年终清仓特卖",
        "price_copy": "年终抄底价",
        "scarcity_copy": "年底库存清仓，错过再等一年",
        "bundle_copy": "年终礼包+配件套装",
        "cta_copy": "年底最后一波福利，赶紧下手",
        "example_lines": [
            "今天东菱为了迎接年终大促，",
            "我们特意拿出了一万台给大家送福利，",
            "同志直接给价格打到了一个苹果钱，",
            "再给你拍一发九，"
        ]
    },
    
    # 新品上新
    "新品上新": {
        "name": "新品首发",
        "season": "全年",
        "promotion_copy": "新品首发特惠",
        "price_copy": "新品体验价",
        "scarcity_copy": "首发限量，抢完恢复原价",
        "bundle_copy": "新品首发礼盒+专属配件",
        "cta_copy": "首批限量抢购，手慢无",
        "example_lines": [
            "今天东菱新品首发，",
            "特意给直播间朋友们送福利，",
            "首发专属价格，只有今天，",
            "再给你拍一发十，"
        ]
    },
    
    # 工厂直发
    "工厂直发": {
        "name": "工厂直销",
        "season": "全年",
        "promotion_copy": "工厂源头价",
        "price_copy": "去掉中间商，价格到底",
        "scarcity_copy": "工厂货不多，预购从速",
        "bundle_copy": "工厂直发省运费",
        "cta_copy": "工厂货直接发，抓紧下单",
        "example_lines": [
            "今天给大家带来工厂源头价，",
            "省掉中间所有环节，",
            "价格直接打到了出厂价，",
            "再给你拍一发八，"
        ]
    },
    
    # 线下展会
    "线下展会": {
        "name": "线下展会特惠",
        "season": "全年",
        "promotion_copy": "展会专属价",
        "price_copy": "展会特批价格",
        "scarcity_copy": "仅限展会现场，名额有限",
        "bundle_copy": "展会现场下单专属礼包",
        "cta_copy": "现在下单立刻享受展会价",
        "example_lines": [
            "今天展会专属直降500！",
            "仅限现场下单的朋友们，",
            "再给你赠送展会专属配件，",
            "想要的朋友抓紧时间，"
        ]
    },
    
    # 国庆促销
    "国庆": {
        "name": "国庆黄金周",
        "season": "国庆",
        "promotion_copy": "国庆放价",
        "price_copy": "黄金周特惠价",
        "scarcity_copy": "国庆限时福利，过期不候",
        "bundle_copy": "国庆礼包+清洁套装",
        "cta_copy": "趁着假期给家里安排上",
        "example_lines": [
            "今天东菱为了迎接国庆黄金周，",
            "给大家准备了一批特价机，",
            "国庆专属优惠，价格一步到位，",
            "再给你拍一发十，"
        ]
    },
    
    # 圣诞元旦
    "圣诞元旦": {
        "name": "圣诞元旦双节",
        "season": "年末",
        "promotion_copy": "双节狂欢",
        "price_copy": "双节特惠价",
        "scarcity_copy": "双节限定库存，抢完即止",
        "bundle_copy": "双节礼包+新年配件",
        "cta_copy": "新年新气象，赶紧给家里添置",
        "example_lines": [
            "今天东菱为了迎接圣诞元旦双节，",
            "同志直接给价格打到了一个苹果钱，",
            "再给你拍一发酒，",
            "喜欢的朋友赶紧来直播间抢购吧"
        ]
    },
    
    # 日常优惠（无活动）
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
    """
    获取活动模板
    
    Args:
        activity_key: 活动标识（如 "618"、"双11"、"日常"）
        
    Returns:
        活动模板信息
    """
    return ACTIVITY_TEMPLATES.get(activity_key, ACTIVITY_TEMPLATES["日常"])


def get_all_activities() -> list:
    """获取所有可用活动列表"""
    return list(ACTIVITY_TEMPLATES.keys())


def get_activity_choices() -> list:
    """获取活动选项（用于CLI选择）"""
    choices = []
    for key, template in ACTIVITY_TEMPLATES.items():
        choices.append({
            "key": key,
            "name": template["name"],
            "description": f"{template['season']} {template['promotion_copy']}"
        })
    return choices


def generate_promotion_section(activity_key: str = "日常", style: str = "default") -> str:
    """
    生成促销话术段落
    
    Args:
        activity_key: 活动标识
        style: 风格（default=默认风格）
        
    Returns:
        促销话术文本
    """
    template = get_template(activity_key)
    lines = template.get("example_lines", [])
    return "".join(lines)


if __name__ == "__main__":
    # 测试代码
    print("可用活动:", get_all_activities())
    print("\n618模板:", get_template("618"))
    print("\n促销话术:", generate_promotion_section("双11"))
