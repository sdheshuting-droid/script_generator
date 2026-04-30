# -*- coding: utf-8 -*-
"""
脚本文案合规检查模块
包含常见广告违规词检测和替换
支持自定义违规词库
"""

import re
from typing import Dict, List, Any, Optional, Tuple
import os
import json


# ==================== 内置违规词库 ====================
DEFAULT_VIOLATION_WORDS = {
    # 绝对化用语
    "最": {
        "words": ["最好", "最佳", "最优", "最便宜", "最有效", "最简单", "最快", "最全能", "最专业"],
        "replacement": "非常好",
        "reason": "绝对化用语"
    },
    "第一": {
        "words": ["第一", "NO.1", "销量第一", "排名第一", "首创第一", "品质第一"],
        "replacement": "领先",
        "reason": "绝对化用语"
    },
    "唯一": {
        "words": ["唯一", "仅有", "独一无二", "独占鳌头"],
        "replacement": "独特",
        "reason": "绝对化用语"
    },
    "顶级": {
        "words": ["顶级", "顶尖", "殿堂级", "王者", "之王"],
        "replacement": "高端",
        "reason": "绝对化用语"
    },
    "国家级": {
        "words": ["国家级", "国字号", "国家免检"],
        "replacement": "优质",
        "reason": "虚假荣誉"
    },
    "世界级": {
        "words": ["世界级", "全球第一", "全球领先"],
        "replacement": "国际品质",
        "reason": "虚假荣誉"
    },
    "绝对": {
        "words": ["绝对", "100%保证", "绝对不", "绝对有效"],
        "replacement": "保证",
        "reason": "绝对化用语"
    },
    # 虚假承诺
    "永": {
        "words": ["永远", "永恒", "永久", "永不掉色", "永不褪色"],
        "replacement": "长期",
        "reason": "虚假承诺"
    },
    "全网": {
        "words": ["全网最低价", "全网最便宜", "全网无敌"],
        "replacement": "优惠价",
        "reason": "虚假宣传"
    },
    # 医疗相关违规
    "治疗": {
        "words": ["治疗", "治愈", "医治", "疗效显著", "药到病除"],
        "replacement": "改善",
        "reason": "医疗宣称"
    },
    "防止": {
        "words": ["防止", "预防", "阻隔", "杜绝", "消灭"],
        "replacement": "减少",
        "reason": "夸大功效"
    },
    # 知识产权违规
    "原装": {
        "words": ["原装进口", "原厂正品"],
        "replacement": "正品",
        "reason": "虚假宣传"
    },
    # 其他违规
    "终极": {
        "words": ["终极", "最终极", "终极版"],
        "replacement": "高级",
        "reason": "绝对化用语"
    }
}


class ComplianceChecker:
    """合规检查器"""
    
    def __init__(self, custom_words_path: Optional[str] = None):
        """
        初始化检查器
        
        Args:
            custom_words_path: 自定义违规词库文件路径
        """
        self.violation_words = DEFAULT_VIOLATION_WORDS.copy()
        
        # 加载自定义词库
        if custom_words_path and os.path.exists(custom_words_path):
            self._load_custom_words(custom_words_path)
    
    def _load_custom_words(self, path: str):
        """加载自定义违规词库（支持 .py 和 .json 格式）"""
        try:
            if path.endswith('.py'):
                # Python 文件：用 importlib 动态加载
                import importlib.util
                spec = importlib.util.spec_from_file_location("custom_compliance_words", path)
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                
                # 尝试获取自定义词库
                custom_words = getattr(module, "CUSTOM_VIOLATION_WORDS", {})
                if not custom_words:
                    # 尝试调用 get_custom_words() 函数
                    get_func = getattr(module, "get_custom_words", None)
                    if get_func and callable(get_func):
                        custom_words = get_func()
                
                if not custom_words:
                    print(f"[合规检查] 自定义词库为空: {path}")
                    return
            else:
                # JSON 文件：直接解析
                with open(path, "r", encoding="utf-8") as f:
                    custom_words = json.load(f)
            
            # 合并到词库
            for category, info in custom_words.items():
                if category in self.violation_words:
                    # 合并词列表
                    existing = set(self.violation_words[category]["words"])
                    existing.update(info.get("words", []))
                    self.violation_words[category]["words"] = list(existing)
                else:
                    self.violation_words[category] = info
                    
            print(f"[合规检查] 已加载自定义违规词库: {path}")
        except Exception as e:
            print(f"[合规检查] 加载自定义词库失败: {str(e)}")
    
    def check(self, text: str, auto_fix: bool = False) -> Dict[str, Any]:
        """
        检查文本合规性
        
        Args:
            text: 待检查文本
            auto_fix: 是否自动修复
            
        Returns:
            检查结果 {
                passed: bool,              # 是否通过
                violations: List[Dict],    # 违规列表
                fixed_text: str,           # 修复后文本（仅当auto_fix=True时）
                summary: Dict              # 汇总信息
            }
        """
        violations = []
        fixed_text = text
        
        for category, info in self.violation_words.items():
            for word in info.get("words", []):
                if word in fixed_text:
                    # 记录违规
                    violations.append({
                        "word": word,
                        "category": category,
                        "reason": info.get("reason", "违规用语"),
                        "suggested_replacement": info.get("replacement", ""),
                        "position": self._find_word_position(fixed_text, word)
                    })
                    
                    # 自动修复
                    if auto_fix:
                        fixed_text = fixed_text.replace(word, info.get("replacement", ""))
        
        # 去重（同一个词可能匹配多次）
        seen = set()
        unique_violations = []
        for v in violations:
            key = v["word"]
            if key not in seen:
                seen.add(key)
                unique_violations.append(v)
        
        passed = len(unique_violations) == 0
        
        result = {
            "passed": passed,
            "violations": unique_violations,
            "summary": {
                "total_violations": len(unique_violations),
                "categories": self._count_by_category(unique_violations)
            }
        }
        
        if auto_fix:
            result["fixed_text"] = fixed_text
        
        return result
    
    def _find_word_position(self, text: str, word: str) -> Dict[str, int]:
        """查找词在文本中的位置"""
        pos = text.find(word)
        if pos >= 0:
            return {"start": pos, "end": pos + len(word)}
        return {"start": -1, "end": -1}
    
    def _count_by_category(self, violations: List[Dict]) -> Dict[str, int]:
        """按类别统计违规"""
        counts = {}
        for v in violations:
            cat = v["category"]
            counts[cat] = counts.get(cat, 0) + 1
        return counts
    
    def fix_text(self, text: str) -> Tuple[str, Dict[str, Any]]:
        """
        修复文本中的违规词
        
        Args:
            text: 待修复文本
            
        Returns:
            (修复后文本, 检查报告)
        """
        result = self.check(text, auto_fix=True)
        return result.get("fixed_text", text), result
    
    def generate_report(self, result: Dict[str, Any]) -> str:
        """生成合规检查报告"""
        lines = [
            "=" * 50,
            "合规检查报告",
            "=" * 50,
            f"检查结果: {'✓ 通过' if result['passed'] else '✗ 未通过'}",
            f"违规词数量: {result['summary']['total_violations']}"
        ]
        
        if result.get("violations"):
            lines.append("")
            lines.append("【违规详情】")
            for i, v in enumerate(result["violations"], 1):
                lines.append(f"  {i}. {v['word']}")
                lines.append(f"     类别: {v['category']}")
                lines.append(f"     原因: {v['reason']}")
                lines.append(f"     建议替换: {v['suggested_replacement']}")
        
        if result.get("summary", {}).get("categories"):
            lines.append("")
            lines.append("【违规分类统计】")
            for cat, count in result["summary"]["categories"].items():
                lines.append(f"  {cat}: {count}处")
        
        lines.append("=" * 50)
        
        return "\n".join(lines)


def check_compliance(text: str, auto_fix: bool = False, 
                     custom_words_path: Optional[str] = None) -> Dict[str, Any]:
    """
    快捷合规检查函数
    
    Args:
        text: 待检查文本
        auto_fix: 是否自动修复
        custom_words_path: 自定义违规词库路径
        
    Returns:
        检查结果
    """
    checker = ComplianceChecker(custom_words_path)
    return checker.check(text, auto_fix)


def fix_compliance(text: str, custom_words_path: Optional[str] = None) -> Tuple[str, Dict]:
    """
    快捷修复函数
    
    Returns:
        (修复后文本, 检查报告)
    """
    checker = ComplianceChecker(custom_words_path)
    return checker.fix_text(text)


def print_compliance_report(result: Dict[str, Any]):
    """打印合规检查报告"""
    checker = ComplianceChecker()
    print(checker.generate_report(result))


# ==================== 产品特定违规词库加载 ====================
def load_product_compliance_words(product_folder: str) -> Optional[str]:
    """
    加载产品特定的违规词库
    
    Args:
        product_folder: 产品文件夹路径
        
    Returns:
        违规词库文件路径，如果不存在则返回None
    """
    compliance_path = os.path.join(product_folder, "compliance_words.py")
    if os.path.exists(compliance_path):
        return compliance_path
    return None


if __name__ == "__main__":
    # 测试代码
    test_texts = [
        "这是全网最低价，绝对有效，最好用的产品！",
        "我们的产品质量是第一，唯一通过国家级认证",
        "永久不褪色，顶级品质，治疗各种问题"
    ]
    
    checker = ComplianceChecker()
    
    for text in test_texts:
        print(f"\n原文: {text}")
        result = checker.check(text, auto_fix=True)
        
        print(f"结果: {'通过' if result['passed'] else '违规'}")
        if result.get("violations"):
            for v in result["violations"]:
                print(f"  - {v['word']} → {v['suggested_replacement']}")
        
        if result.get("fixed_text"):
            print(f"修复后: {result['fixed_text']}")
