# -*- coding: utf-8 -*-
"""
原始文案骨架动态解析模块
通过LLM分析原始文案，自动识别逻辑段落模块
每个模块可独立配置：调整长度、语气、是否保留
解析结果保存为JSON格式，方便后续比对和调整
"""

import json
import os
from typing import Dict, List, Any, Optional
from llm_provider import call_llm, call_llm_json


class SkeletonParser:
    """原始文案骨架解析器"""
    
    def __init__(self, original_script_path: str, product_id: str = None):
        """
        初始化解析器
        
        Args:
            original_script_path: 原始文案文件路径
            product_id: 产品ID（用于缓存）
        """
        self.original_script_path = original_script_path
        self.product_id = product_id or "default"
        self.original_content = None
        self.skeleton = None
        self._load_original()
    
    def _load_original(self):
        """加载原始文案"""
        if not os.path.exists(self.original_script_path):
            raise FileNotFoundError(f"原始文案文件不存在: {self.original_script_path}")
        
        with open(self.original_script_path, "r", encoding="utf-8") as f:
            self.original_content = f.read()
    
    def parse(self, force_reparse: bool = False) -> Dict[str, Any]:
        """
        动态解析原始文案骨架
        
        Args:
            force_reparse: 是否强制重新解析（忽略缓存）
            
        Returns:
            解析后的骨架结构（JSON）
        """
        # 检查缓存
        cache_path = self._get_cache_path()
        if not force_reparse and os.path.exists(cache_path):
            with open(cache_path, "r", encoding="utf-8") as f:
                self.skeleton = json.load(f)
            print(f"[骨架解析] 已从缓存加载: {cache_path}")
            return self.skeleton
        
        print("[骨架解析] 正在通过LLM分析原始文案结构...")
        
        # 构建解析提示词
        prompt = f"""你是专业的短视频脚本分析师。请分析以下原始文案的结构和组成。

原始文案：
---
{self.original_content}
---

请按照以下要求进行结构化解析：

1. **段落拆分**：将文案按自然的语义段落拆分成多个模块
2. **模块分类**：识别每个段落的功能类型（钩子段、痛点段、产品引入段、功能演示段、促销段、CTA段、故事段等）
3. **关键要素**：提取每个段落的关键要素：
   - 核心表达/句式
   - 是否包含时间对比
   - 是否包含痛点描述
   - 是否包含产品信息
   - 是否包含促销信息
   - 语气风格（怀旧/吐槽/焦虑/轻松/紧迫等）
4. **保留规则**：标注每个段落在仿写时必须保留的核心要素

请返回JSON格式，结构如下：
```json
{{
    "total_paragraphs": <段落总数>,
    "modules": [
        {{
            "index": <序号，从1开始>,
            "type": "<类型：hook|pain_point|product_intro|feature_demo|promotion|cta|story|narrative|comparison|authority>",
            "raw_text": "<原始文本>",
            "key_elements": {{
                "has_time_comparison": <是否包含时间对比>,
                "has_pain_point": <是否包含痛点描述>,
                "has_product_info": <是否包含产品信息>,
                "has_promotion": <是否包含促销信息>,
                "has_cta": <是否包含行动号召>,
                "style": "<语气风格>"
            }},
            "must_preserve": "<仿写时必须保留的核心句式或表达>",
            "can_replace": ["<可以替换的元素列表>"],
            "suggested_modifications": {{
                "audience_adaptable": <是否可适配人群>,
                "scene_adaptable": <是否可适配场景>,
                "emotion_adjustable": "<语气可调整程度：fixed/minor/major>"
            }}
        }}
    ],
    "overall_structure": "<整体结构描述>",
    "writing_style": "<写作风格特点描述>",
    "promotion_pattern": "<促销话术模式>"
}}
```

只返回JSON，不要有任何其他解释文字。"""
        
        try:
            # 使用 call_llm_json 统一解析，自动处理 markdown 代码块等格式
            self.skeleton = call_llm_json(prompt, temperature=0.3, max_tokens=4000)
            
            # 保存缓存
            self._save_cache()
            print(f"[骨架解析] 解析完成，共识别 {len(self.skeleton['modules'])} 个段落模块")
            
            return self.skeleton
            
        except Exception as e:
            print(f"[骨架解析] 解析失败: {str(e)}")
            # 降级处理：返回简单的段落列表
            return self._fallback_parse()
    
    def _fallback_parse(self) -> Dict[str, Any]:
        """降级解析：当LLM解析失败时使用简单规则"""
        print("[骨架解析] 使用降级解析模式...")
        
        lines = [line.strip() for line in self.original_content.split("\n") if line.strip()]
        
        modules = []
        for i, line in enumerate(lines, 1):
            module_type = self._guess_module_type(line)
            modules.append({
                "index": i,
                "type": module_type,
                "raw_text": line,
                "key_elements": {
                    "has_time_comparison": "年前" in line or "以前" in line,
                    "has_pain_point": any(kw in line for kw in ["累", "脏", "难", "麻烦", "费", "伤"]),
                    "has_product_info": "它" in line or "这个" in line,
                    "has_promotion": any(kw in line for kw in ["优惠", "福利", "降价", "免费", "赠送"]),
                    "has_cta": any(kw in line for kw in ["点击", "赶紧", "快来", "抢购", "下单"]),
                    "style": "口语化"
                },
                "must_preserve": line,
                "can_replace": ["人群", "场景", "情绪词"],
                "suggested_modifications": {
                    "audience_adaptable": True,
                    "scene_adaptable": True,
                    "emotion_adjustable": "minor"
                }
            })
        
        self.skeleton = {
            "total_paragraphs": len(modules),
            "modules": modules,
            "overall_structure": "线性叙事结构",
            "writing_style": "口语化、接地气",
            "promotion_pattern": "简洁自然的促销表达"
        }
        
        self._save_cache()
        return self.skeleton
    
    def _guess_module_type(self, text: str) -> str:
        """猜测文本段落类型"""
        if any(kw in text for kw in ["年前", "以前", "看看", "如果有了"]):
            return "hook"
        elif any(kw in text for kw in ["累", "脏", "难", "麻烦", "费", "伤", "天敌"]):
            return "pain_point"
        elif any(kw in text for kw in ["产品", "机器", "机器", "新款", "黑科技"]):
            return "product_intro"
        elif any(kw in text for kw in ["优惠", "福利", "降价", "免费", "赠送", "大促", "限量"]):
            return "promotion"
        elif any(kw in text for kw in ["点击", "赶紧", "快来", "抢购", "下单", "喜欢", "拍"]):
            return "cta"
        elif any(kw in text for kw in ["大家好", "我是", "工厂", "今天"]):
            return "story"
        else:
            return "narrative"
    
    def _get_cache_path(self) -> str:
        """获取缓存文件路径"""
        cache_dir = os.path.dirname(self.original_script_path)
        return os.path.join(cache_dir, f"skeleton_cache_{self.product_id}.json")
    
    def _save_cache(self):
        """保存解析缓存"""
        cache_path = self._get_cache_path()
        with open(cache_path, "w", encoding="utf-8") as f:
            json.dump(self.skeleton, f, ensure_ascii=False, indent=2)
    
    def get_module_count(self) -> int:
        """获取段落数量"""
        if self.skeleton is None:
            self.parse()
        return self.skeleton.get("total_paragraphs", 0)
    
    def get_module_types(self) -> List[str]:
        """获取所有段落类型"""
        if self.skeleton is None:
            self.parse()
        return [m["type"] for m in self.skeleton.get("modules", [])]
    
    def get_full_skeleton_text(self) -> str:
        """获取完整骨架文本（按顺序拼接所有必须保留内容）"""
        if self.skeleton is None:
            self.parse()
        
        texts = []
        for module in self.skeleton.get("modules", []):
            texts.append(module.get("must_preserve", ""))
        
        return "\n".join(texts)
    
    def generate_skeleton_prompt(self, version_info: Dict[str, str], 
                                  product_config: Any) -> str:
        """
        生成基于骨架的仿写提示词
        
        Args:
            version_info: 版本信息 {emotion, audience, scene, hook}
            product_config: 产品配置对象
            
        Returns:
            完整的仿写提示词
        """
        if self.skeleton is None:
            self.parse()
        
        # 构建骨架描述
        skeleton_desc = []
        for i, module in enumerate(self.skeleton.get("modules", []), 1):
            module_desc = f"【段落{i}】({module['type']})"
            module_desc += f"\n原始: {module['raw_text']}"
            module_desc += f"\n必须保留: {module['must_preserve']}"
            if module.get('can_replace'):
                module_desc += f"\n可替换: {', '.join(module['can_replace'])}"
            skeleton_desc.append(module_desc)
        
        prompt = f"""【核心铁律（违反即不合格）】
1、100%保留原版文案的所有结构、句式、语气、段落顺序和口语化表达，骨架丝毫不改
2、只替换：场景、痛点、产品细节、人群适配内容，不删、不改、不增原文任何句式
3、全程使用{product_config.PRODUCT_NAMES[0]}的固定参数，禁止编造任何产品信息
4、仿写原文风格：促销部分要简洁自然，只选1-2个核心卖点提及，不要堆砌所有卖点
5、开头前3秒钩子固定使用：{version_info['hook']}
6、目标人群：{version_info['audience']}，整体情绪：{version_info['emotion']}，核心场景：{version_info['scene']}
7、输出完整的短视频口播文案，风格接地气，符合带货节奏

【原版固定骨架（按顺序逐段仿写）】
{chr(10).join(skeleton_desc)}

【产品信息】
产品名称：{product_config.PRODUCT_NAMES[0]}
核心技术参数：{json.dumps(product_config.CORE_TECHNICAL_PARAMS, ensure_ascii=False)}

【产品核心卖点（仅参考，仿写时选择性使用1-2个）】
{json.dumps(product_config.CORE_SELLING_POINTS, ensure_ascii=False, indent=2)[:2000]}

【产品核心痛点（仅参考）】
{json.dumps(product_config.CORE_PAIN_POINTS, ensure_ascii=False)[:1500]}
"""
        
        return prompt
    
    def validate_structure(self, generated_text: str) -> Dict[str, Any]:
        """
        验证生成文案的结构是否与骨架一致
        
        Returns:
            验证结果 {passed: bool, issues: List[str]}
        """
        if self.skeleton is None:
            self.parse()
        
        issues = []
        
        # 1. 检查段落数量
        original_count = len(self.skeleton.get("modules", []))
        # 简单估算生成文本的段落（按换行或句号分割）
        generated_lines = [l.strip() for l in generated_text.split("\n") if l.strip()]
        if len(generated_lines) < original_count * 0.5:
            issues.append(f"段落数量可能不足：期望约{original_count}段，实际约{len(generated_lines)}段")
        
        # 2. 检查关键句式是否保留
        for module in self.skeleton.get("modules", []):
            must_preserve = module.get("must_preserve", "")
            if must_preserve and len(must_preserve) > 5:
                # 检查关键短句是否出现在生成文本中
                key_phrases = must_preserve.split("，")[:2]  # 取前两个短句
                for phrase in key_phrases:
                    phrase = phrase.strip()
                    if phrase and phrase not in generated_text:
                        # 宽松检查：只要有关键词就行
                        key_words = [w for w in phrase if len(w) > 2]
                        if not any(w in generated_text for w in key_words[:2]):
                            issues.append(f"可能丢失关键句式: {phrase[:20]}...")
        
        # 3. 检查段落顺序（基于类型序列）
        module_types = [m["type"] for m in self.skeleton.get("modules", [])]
        # 这里简化处理，实际可以用更复杂的NLP
        
        passed = len(issues) == 0
        
        return {
            "passed": passed,
            "issues": issues,
            "module_count_original": original_count,
            "module_count_generated": len(generated_lines)
        }
    
    def export_skeleton_json(self) -> str:
        """导出骨架JSON（用于调试）"""
        if self.skeleton is None:
            self.parse()
        return json.dumps(self.skeleton, ensure_ascii=False, indent=2)


def parse_original_script(script_path: str, product_id: str = None) -> Dict[str, Any]:
    """
    快捷函数：解析原始文案骨架
    
    使用方式：
        from skeleton_parser import parse_original_script
        skeleton = parse_original_script("products/7901/original_script.txt")
    """
    parser = SkeletonParser(script_path, product_id)
    return parser.parse()


if __name__ == "__main__":
    # 测试代码
    import sys
    if len(sys.argv) > 1:
        path = sys.argv[1]
        parser = SkeletonParser(path)
        skeleton = parser.parse()
        print(json.dumps(skeleton, ensure_ascii=False, indent=2))
