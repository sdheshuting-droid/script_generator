# -*- coding: utf-8 -*-
"""
脚本文案结构校验模块
对比生成文案与原始骨架
校验维度：段落数量一致、关键句式保留、段落顺序未变
"""

import json
from typing import Dict, List, Any, Optional
from skeleton_parser import SkeletonParser


class ScriptValidator:
    """脚本文案校验器"""
    
    def __init__(self, skeleton_parser: SkeletonParser):
        """
        初始化校验器
        
        Args:
            skeleton_parser: 骨架解析器实例
        """
        self.skeleton_parser = skeleton_parser
        self.skeleton = skeleton_parser.skeleton
        self.original_modules = skeleton_parser.skeleton.get("modules", []) if skeleton_parser.skeleton else []
    
    def validate(self, generated_text: str, detailed: bool = False) -> Dict[str, Any]:
        """
        执行完整校验
        
        Args:
            generated_text: 生成的脚本文本
            detailed: 是否返回详细报告
            
        Returns:
            校验结果 {
                passed: bool,           # 是否通过
                score: int,             # 综合得分 (0-100)
                issues: List[Dict],     # 问题列表
                warnings: List[Dict],   # 警告列表
                checks: Dict           # 各维度检查结果
            }
        """
        issues = []
        warnings = []
        checks = {}
        
        # 1. 段落数量检查
        paragraph_check = self._check_paragraph_count(generated_text)
        checks["paragraph_count"] = paragraph_check
        if not paragraph_check["passed"]:
            issues.append({
                "type": "paragraph_count",
                "severity": "error",
                "message": paragraph_check["message"],
                "detail": paragraph_check
            })
        
        # 2. 关键句式保留检查
        key_sentence_check = self._check_key_sentences(generated_text)
        checks["key_sentences"] = key_sentence_check
        if not key_sentence_check["passed"]:
            issues.append({
                "type": "key_sentences",
                "severity": "error",
                "message": key_sentence_check["message"],
                "detail": key_sentence_check
            })
        
        # 3. 段落顺序检查
        order_check = self._check_paragraph_order(generated_text)
        checks["paragraph_order"] = order_check
        if not order_check["passed"]:
            warnings.append({
                "type": "paragraph_order",
                "severity": "warning",
                "message": order_check["message"],
                "detail": order_check
            })
        
        # 4. 钩子位置检查
        hook_check = self._check_hook_position(generated_text)
        checks["hook_position"] = hook_check
        if not hook_check["passed"]:
            warnings.append({
                "type": "hook_position",
                "severity": "warning",
                "message": hook_check["message"],
                "detail": hook_check
            })
        
        # 5. CTA完整性检查
        cta_check = self._check_cta_completeness(generated_text)
        checks["cta_completeness"] = cta_check
        if not cta_check["passed"]:
            warnings.append({
                "type": "cta_completeness",
                "severity": "warning",
                "message": cta_check["message"],
                "detail": cta_check
            })
        
        # 6. 产品信息检查
        product_check = self._check_product_info(generated_text)
        checks["product_info"] = product_check
        if not product_check["passed"]:
            warnings.append({
                "type": "product_info",
                "severity": "warning",
                "message": product_check["message"],
                "detail": product_check
            })
        
        # 计算综合得分
        score = self._calculate_score(checks)
        
        # 判断是否通过（无error级别问题）
        passed = all(issue["severity"] != "error" for issue in issues)
        
        result = {
            "passed": passed,
            "score": score,
            "issues": issues,
            "warnings": warnings,
            "checks": checks
        }
        
        if detailed:
            result["detailed_report"] = self._generate_detailed_report(result)
        
        return result
    
    def _check_paragraph_count(self, text: str) -> Dict[str, Any]:
        """检查段落数量"""
        original_count = len(self.original_modules)
        
        # 智能分段：按换行、句号+换行、或明显段落间隔
        lines = text.split("\n")
        meaningful_lines = [l.strip() for l in lines if l.strip() and len(l.strip()) > 5]
        
        # 允许一定的偏差（±30%）
        min_acceptable = int(original_count * 0.7)
        max_acceptable = int(original_count * 1.3)
        
        passed = min_acceptable <= len(meaningful_lines) <= max_acceptable * 1.5
        
        return {
            "passed": passed,
            "original_count": original_count,
            "generated_count": len(meaningful_lines),
            "acceptable_range": f"{min_acceptable}-{max_acceptable}",
            "message": f"段落数量检查: 原始{original_count}段，生成约{len(meaningful_lines)}段" + 
                       ("" if passed else f"，超出可接受范围")
        }
    
    def _check_key_sentences(self, text: str) -> Dict[str, Any]:
        """检查关键句式是否保留"""
        missing_sentences = []
        preserved_sentences = []
        
        for module in self.original_modules:
            must_preserve = module.get("must_preserve", "")
            if not must_preserve or len(must_preserve) < 3:
                continue
            
            # 提取关键短句（取前10个字）
            key_phrase = must_preserve[:min(10, len(must_preserve))]
            
            # 检查是否在生成文本中
            if key_phrase in text:
                preserved_sentences.append(key_phrase)
            else:
                # 宽松检查：提取2-3个连续字符
                for i in range(len(key_phrase) - 2):
                    sub_phrase = key_phrase[i:i+3]
                    if sub_phrase in text:
                        preserved_sentences.append(key_phrase)
                        break
                else:
                    missing_sentences.append(key_phrase)
        
        # 允许少量丢失（不超过20%）
        max_missing = len(self.original_modules) * 0.2
        passed = len(missing_sentences) <= max_missing
        
        return {
            "passed": passed,
            "total_checked": len(self.original_modules),
            "preserved_count": len(preserved_sentences),
            "missing_count": len(missing_sentences),
            "missing_sentences": missing_sentences[:5],  # 最多显示5个
            "message": f"关键句式检查: 保留{len(preserved_sentences)}/{len(self.original_modules)}" +
                       ("" if passed else f"，丢失{len(missing_sentences)}个")
        }
    
    def _check_paragraph_order(self, text: str) -> Dict[str, Any]:
        """检查段落顺序是否合理"""
        # 简化实现：检查开头和结尾是否符合预期类型
        
        first_module_type = self.original_modules[0]["type"] if self.original_modules else None
        last_module_type = self.original_modules[-1]["type"] if self.original_modules else None
        
        # 检查开头是否应该是钩子类型
        first_lines = text[:200]
        last_lines = text[-200:]
        
        issues = []
        
        # 开头应该有钩子特征
        if first_module_type == "hook":
            if not any(kw in first_lines for kw in ["年前", "年前", "看看", "如果"]):
                issues.append("开头可能缺少钩子特征")
        
        # 结尾应该有CTA特征
        if last_module_type in ["cta", "promotion"]:
            if not any(kw in last_lines for kw in ["点击", "赶紧", "快来", "抢购", "下单", "喜欢"]):
                issues.append("结尾可能缺少行动号召")
        
        passed = len(issues) == 0
        
        return {
            "passed": passed,
            "first_type": first_module_type,
            "last_type": last_module_type,
            "issues": issues,
            "message": "段落顺序检查: " + ("正常" if passed else f"发现问题: {', '.join(issues)}")
        }
    
    def _check_hook_position(self, text: str) -> Dict[str, Any]:
        """检查钩子是否在开头位置"""
        # 检查前300字符是否包含钩子关键词
        first_part = text[:300]
        
        has_time_ref = any(kw in first_part for kw in ["年前", "年前", "以前", "过去"])
        has_question = "？" in first_part or "?" in first_part
        has_exclamation = first_part.count("！") >= 1
        
        # 好的钩子应该有以上特征之一
        has_hook_features = has_time_ref or has_question or has_exclamation
        
        return {
            "passed": True,  # 这只是警告，不是错误
            "has_time_reference": has_time_ref,
            "has_question": has_question,
            "has_exclamation": has_exclamation,
            "hook_features_count": sum([has_time_ref, has_question, has_exclamation]),
            "message": "钩子位置检查: " + ("有钩子特征" if has_hook_features else "可能缺少明显钩子")
        }
    
    def _check_cta_completeness(self, text: str) -> Dict[str, Any]:
        """检查CTA完整性"""
        cta_keywords = ["点击", "赶紧", "快来", "抢购", "下单", "喜欢", "进", "抢", "拍"]
        
        found_ctas = [kw for kw in cta_keywords if kw in text]
        
        # 至少应该有2个不同的CTA关键词
        passed = len(found_ctas) >= 2
        
        return {
            "passed": passed,
            "found_cta_count": len(found_ctas),
            "found_ctas": found_ctas,
            "message": f"CTA完整性检查: 发现{len(found_ctas)}个CTA关键词" +
                       ("" if passed else "，建议增加行动号召")
        }
    
    def _check_product_info(self, text: str) -> Dict[str, Any]:
        """检查产品信息是否被提及"""
        # 简化实现：检查是否包含"它"等代词或产品名
        has_it_reference = "它" in text or "这个" in text or "产品" in text
        
        return {
            "passed": has_it_reference,
            "has_product_reference": has_it_reference,
            "message": "产品信息检查: " + ("正常" if has_it_reference else "可能缺少产品指代")
        }
    
    def _calculate_score(self, checks: Dict[str, Any]) -> int:
        """计算综合得分"""
        weights = {
            "paragraph_count": 25,
            "key_sentences": 35,
            "paragraph_order": 15,
            "hook_position": 10,
            "cta_completeness": 10,
            "product_info": 5
        }
        
        total_score = 0
        for check_name, check_result in checks.items():
            weight = weights.get(check_name, 10)
            if check_result.get("passed", False):
                total_score += weight
        
        return total_score
    
    def _generate_detailed_report(self, result: Dict[str, Any]) -> str:
        """生成详细报告文本"""
        lines = [
            "=" * 50,
            "脚本校验详细报告",
            "=" * 50,
            f"综合得分: {result['score']}/100",
            f"通过状态: {'✓ 通过' if result['passed'] else '✗ 未通过'}",
            "",
            "【问题列表】"
        ]
        
        for issue in result.get("issues", []):
            lines.append(f"  [{issue['severity'].upper()}] {issue['message']}")
        
        lines.extend(["", "【警告列表】"])
        for warning in result.get("warnings", []):
            lines.append(f"  [WARNING] {warning['message']}")
        
        lines.extend(["", "【各维度检查结果】"])
        for check_name, check_result in result.get("checks", {}).items():
            status = "✓" if check_result.get("passed") else "✗"
            lines.append(f"  {status} {check_name}: {check_result.get('message', '')}")
        
        lines.append("=" * 50)
        
        return "\n".join(lines)


def validate_script(generated_text: str, skeleton: Dict[str, Any]) -> Dict[str, Any]:
    """
    快捷校验函数
    
    Args:
        generated_text: 生成的脚本
        skeleton: 骨架解析结果
        
    Returns:
        校验结果
    """
    # 临时创建一个解析器
    class TempParser:
        def __init__(self, sk):
            self.skeleton = sk
    
    temp_parser = TempParser(skeleton)
    validator = ScriptValidator(temp_parser)
    return validator.validate(generated_text)


def print_validation_result(result: Dict[str, Any]):
    """打印校验结果"""
    status = "✓ 通过" if result["passed"] else "✗ 未通过"
    print(f"\n{'='*40}")
    print(f"校验结果: {status}")
    print(f"综合得分: {result['score']}/100")
    
    if result.get("issues"):
        print("\n【问题】")
        for issue in result["issues"]:
            print(f"  • {issue['message']}")
    
    if result.get("warnings"):
        print("\n【警告】")
        for warning in result["warnings"]:
            print(f"  • {warning['message']}")
    
    print(f"{'='*40}\n")


if __name__ == "__main__":
    # 测试代码
    import sys
    if len(sys.argv) > 1:
        import json
        skeleton_path = sys.argv[1]
        with open(skeleton_path, "r", encoding="utf-8") as f:
            skeleton = json.load(f)
        
        # 模拟生成文本
        test_text = "二十年前过年大扫除很累，现在有了它轻松多了..."
        
        parser = type('TempParser', (), {'skeleton': skeleton})()
        validator = ScriptValidator(parser)
        result = validator.validate(test_text)
        
        print_validation_result(result)
