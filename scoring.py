# -*- coding: utf-8 -*-
"""
钩子评分机制模块
对钩子进行多维度评分（冲击力/人群匹配度/场景匹配度）
评分由LLM完成
历史钩子库按评分排序
支持用户反馈（点赞/踩）更新评分
"""

import json
import os
from typing import Dict, List, Any, Optional
from datetime import datetime
from llm_provider import call_llm_json
import shutil


# ==================== 评分维度定义 ====================
SCORING_DIMENSIONS = {
    "impact": {
        "name": "冲击力",
        "description": "钩子是否能在前3秒吸引用户注意力，引发好奇心或情感共鸣",
        "weight": 0.4
    },
    "audience_match": {
        "name": "人群匹配度",
        "description": "钩子是否精准戳中目标人群的痛点或需求",
        "weight": 0.35
    },
    "scene_match": {
        "name": "场景匹配度",
        "description": "钩子是否与指定使用场景高度相关",
        "weight": 0.25
    }
}


class HookScorer:
    """钩子评分器"""
    
    def __init__(self, hooks_library_path: Optional[str] = None):
        """
        初始化评分器
        
        Args:
            hooks_library_path: 钩子库文件路径
        """
        self.hooks_library_path = hooks_library_path
        self.hooks_library = []
        
        if hooks_library_path and os.path.exists(hooks_library_path):
            self._load_library()
    
    def _load_library(self):
        """加载钩子库"""
        try:
            with open(self.hooks_library_path, "r", encoding="utf-8") as f:
                self.hooks_library = json.load(f)
            print(f"[钩子评分] 已加载钩子库: {len(self.hooks_library)}条记录")
        except Exception as e:
            print(f"[钩子评分] 加载钩子库失败: {str(e)}")
            self.hooks_library = []
    
    def _save_library(self):
        """保存钩子库"""
        if not self.hooks_library_path:
            return
        
        # 确保目录存在
        os.makedirs(os.path.dirname(self.hooks_library_path), exist_ok=True)
        
        with open(self.hooks_library_path, "w", encoding="utf-8") as f:
            json.dump(self.hooks_library, f, ensure_ascii=False, indent=2)
    
    def score_hook(self, hook: str, audience: str, scene: str, 
                   emotion: str = None, auto_save: bool = True) -> Dict[str, Any]:
        """
        对钩子进行评分
        
        Args:
            hook: 钩子文本
            audience: 目标人群
            scene: 使用场景
            emotion: 情绪类型（可选）
            auto_save: 是否自动保存到库
            
        Returns:
            评分结果 {
                hook: str,
                scores: {dimension: score},
                total_score: float,
                feedback: str,
                timestamp: str
            }
        """
        print(f"[钩子评分] 正在评分: {hook[:30]}...")
        
        # 构建评分提示词
        emotion_context = f"，整体情绪：{emotion}" if emotion else ""
        
        prompt = f"""你是短视频钩子评分专家。请对以下钩子进行多维度评分。

【待评分钩子】
"{hook}"

【目标人群】
{audience}

【使用场景】
{scene}{emotion_context}

【评分维度】
1. 冲击力 (1-10分): 钩子是否能在前3秒吸引用户注意力？
   - 10分: 极具冲击力，让人忍不住想看下去
   - 7分: 有一定吸引力，能引起好奇心
   - 4分: 较为平淡，缺乏亮点
   - 1分: 完全无吸引力

2. 人群匹配度 (1-10分): 钩子是否精准戳中目标人群痛点？
   - 10分: 完美匹配，人群看到就会觉得"说的就是我"
   - 7分: 基本匹配，人群能产生共鸣
   - 4分: 匹配度一般，部分人群可能无感
   - 1分: 完全不匹配

3. 场景匹配度 (1-10分): 钩子是否与指定场景高度相关？
   - 10分: 场景代入感极强，让人马上联想到具体场景
   - 7分: 场景相关性好，用户能联想到使用场景
   - 4分: 场景关联一般
   - 1分: 场景完全不匹配

【输出要求】
请返回JSON格式：
{{
    "impact": <冲击力分数1-10>,
    "audience_match": <人群匹配度分数1-10>,
    "scene_match": <场景匹配度分数1-10>,
    "feedback": "<简短评价和建议>",
    "suggested_improvement": "<优化建议（如果分数<7）>"
}}

只返回JSON，不要有任何其他文字。"""
        
        try:
            result = call_llm_json(prompt, temperature=0.3, max_tokens=500)
            
            # 计算总分（加权平均）
            total_score = (
                result.get("impact", 5) * SCORING_DIMENSIONS["impact"]["weight"] +
                result.get("audience_match", 5) * SCORING_DIMENSIONS["audience_match"]["weight"] +
                result.get("scene_match", 5) * SCORING_DIMENSIONS["scene_match"]["weight"]
            )
            
            # 构造评分记录
            score_record = {
                "hook": hook,
                "audience": audience,
                "scene": scene,
                "emotion": emotion,
                "scores": {
                    "impact": result.get("impact", 5),
                    "audience_match": result.get("audience_match", 5),
                    "scene_match": result.get("scene_match", 5)
                },
                "total_score": round(total_score, 2),
                "feedback": result.get("feedback", ""),
                "suggested_improvement": result.get("suggested_improvement", ""),
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "user_likes": 0,
                "user_dislikes": 0
            }
            
            # 自动保存到库
            if auto_save:
                self._add_to_library(score_record)
                print(f"[钩子评分] 评分完成: {total_score:.1f}分，已保存")
            
            return score_record
            
        except Exception as e:
            print(f"[钩子评分] 评分失败: {str(e)}")
            # 返回默认评分
            return {
                "hook": hook,
                "audience": audience,
                "scene": scene,
                "emotion": emotion,
                "scores": {"impact": 5, "audience_match": 5, "scene_match": 5},
                "total_score": 5.0,
                "feedback": "评分失败，使用默认分数",
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "user_likes": 0,
                "user_dislikes": 0
            }
    
    def _add_to_library(self, score_record: Dict):
        """添加评分记录到库"""
        # 检查是否已存在
        for i, record in enumerate(self.hooks_library):
            if record.get("hook") == score_record.get("hook"):
                # 更新已有记录（保留用户反馈）
                score_record["user_likes"] = record.get("user_likes", 0)
                score_record["user_dislikes"] = record.get("user_dislikes", 0)
                self.hooks_library[i] = score_record
                self._sort_library()
                self._save_library()
                return
        
        # 添加新记录
        self.hooks_library.append(score_record)
        self._sort_library()
        self._save_library()
    
    def update_feedback(self, hook: str, feedback: int) -> Dict[str, Any]:
        """
        更新用户反馈
        
        Args:
            hook: 钩子文本
            feedback: 1=踩, 2=点赞
            
        Returns:
            更新后的记录
        """
        for record in self.hooks_library:
            if record.get("hook") == hook:
                if feedback == 2:  # 点赞
                    record["user_likes"] = record.get("user_likes", 0) + 1
                    # 调整总分向上
                    current_score = record.get("total_score", 7)
                    record["total_score"] = min(10, current_score + 0.3)
                elif feedback == 1:  # 踩
                    record["user_dislikes"] = record.get("user_dislikes", 0) + 1
                    # 调整总分向下
                    current_score = record.get("total_score", 7)
                    record["total_score"] = max(1, current_score - 0.5)
                
                self._sort_library()
                self._save_library()
                return record
        
        raise ValueError(f"钩子库中未找到该钩子: {hook[:50]}...")
    
    def _sort_library(self):
        """按评分排序钩子库"""
        self.hooks_library.sort(key=lambda x: x.get("total_score", 0), reverse=True)
    
    def get_top_hooks(self, count: int = 10, 
                      audience: str = None, scene: str = None) -> List[Dict[str, Any]]:
        """
        获取高分钩子
        
        Args:
            count: 返回数量
            audience: 筛选人群（可选）
            scene: 筛选场景（可选）
            
        Returns:
            高分钩子列表
        """
        hooks = self.hooks_library
        
        # 按条件筛选
        if audience:
            hooks = [h for h in hooks if audience in h.get("audience", "")]
        if scene:
            hooks = [h for h in hooks if scene in h.get("scene", "")]
        
        return hooks[:count]
    
    def get_hooks_by_dimension(self, dimension: str, min_score: float = 7.0) -> List[Dict]:
        """获取特定维度的高分钩子"""
        if dimension not in ["impact", "audience_match", "scene_match"]:
            return []
        
        return [h for h in self.hooks_library 
                if h.get("scores", {}).get(dimension, 0) >= min_score]
    
    def get_low_score_hooks(self, max_score: float = 5.0) -> List[Dict]:
        """获取低分钩子（用户踩过的）"""
        return [h for h in self.hooks_library 
                if h.get("total_score", 10) <= max_score or h.get("user_dislikes", 0) > 0]
    
    def get_statistics(self) -> Dict[str, Any]:
        """获取钩子库统计信息"""
        if not self.hooks_library:
            return {
                "total_hooks": 0,
                "average_score": 0,
                "by_dimension": {},
                "top_hooks_count": 0
            }
        
        total_scores = [h.get("total_score", 0) for h in self.hooks_library]
        
        by_dimension = {}
        for dim in ["impact", "audience_match", "scene_match"]:
            scores = [h.get("scores", {}).get(dim, 0) for h in self.hooks_library if h.get("scores", {}).get(dim)]
            if scores:
                by_dimension[dim] = {
                    "average": round(sum(scores) / len(scores), 2),
                    "max": max(scores),
                    "min": min(scores)
                }
        
        return {
            "total_hooks": len(self.hooks_library),
            "average_score": round(sum(total_scores) / len(total_scores), 2),
            "max_score": max(total_scores),
            "min_score": min(total_scores),
            "by_dimension": by_dimension,
            "excellent_hooks_count": len([s for s in total_scores if s >= 8.0]),
            "good_hooks_count": len([s for s in total_scores if 6.0 <= s < 8.0]),
            "total_likes": sum(h.get("user_likes", 0) for h in self.hooks_library),
            "total_dislikes": sum(h.get("user_dislikes", 0) for h in self.hooks_library)
        }
    
    def export_report(self) -> str:
        """导出钩子库报告"""
        stats = self.get_statistics()
        
        lines = [
            "=" * 50,
            "钩子库统计报告",
            "=" * 50,
            f"总钩子数: {stats['total_hooks']}",
            f"平均评分: {stats['average_score']}",
            f"最高评分: {stats['max_score']}",
            f"用户点赞: {stats.get('total_likes', 0)}",
            f"用户踩: {stats.get('total_dislikes', 0)}",
            "",
            "【各维度平均分】"
        ]
        
        for dim, info in stats.get("by_dimension", {}).items():
            dim_name = SCORING_DIMENSIONS.get(dim, {}).get("name", dim)
            lines.append(f"  {dim_name}: {info['average']}")
        
        if stats.get("excellent_hooks_count"):
            lines.append(f"\n优秀钩子 (≥8分): {stats['excellent_hooks_count']}个")
        
        lines.append("")
        lines.append("【TOP 10 高分钩子】")
        
        top_hooks = self.get_top_hooks(10)
        for i, hook in enumerate(top_hooks, 1):
            lines.append(f"\n{i}. {hook['hook']}")
            lines.append(f"   评分: {hook['total_score']} | " +
                        f"冲击力:{hook['scores']['impact']} | " +
                        f"人群:{hook['scores']['audience_match']} | " +
                        f"场景:{hook['scores']['scene_match']}")
            lines.append(f"   👍{hook.get('user_likes', 0)} 👎{hook.get('user_dislikes', 0)}")
        
        lines.append("=" * 50)
        
        return "\n".join(lines)


def score_hook(hook: str, audience: str, scene: str, emotion: str = None,
               hooks_library_path: str = None) -> Dict[str, Any]:
    """
    快捷评分函数
    
    Args:
        hook: 钩子文本
        audience: 目标人群
        scene: 使用场景
        emotion: 情绪类型
        hooks_library_path: 钩子库路径
        
    Returns:
        评分结果
    """
    scorer = HookScorer(hooks_library_path)
    return scorer.score_hook(hook, audience, scene, emotion)


if __name__ == "__main__":
    # 测试代码
    scorer = HookScorer()
    
    # 测试评分
    result = scorer.score_hook(
        hook="20年前大扫除全家累到瘫，现在1台机器就搞定！",
        audience="中年主妇",
        scene="年终全屋深度大扫除",
        emotion="怀旧感慨"
    )
    
    print(json.dumps(result, ensure_ascii=False, indent=2))
    
    # 导出报告
    print("\n" + scorer.export_report())
