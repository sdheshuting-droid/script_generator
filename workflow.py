# -*- coding: utf-8 -*-
"""
短视频脚本生成器 - 主工作流
整合所有模块：骨架解析、LLM生成、校验、合规检查、评分
支持并行生成和历史管理
"""

import os
import sys
import json
import time
import shutil
import importlib.util
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, List, Any, Optional, Tuple

# 添加当前目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from llm_provider import LLMProvider
from skeleton_parser import SkeletonParser
from validator import ScriptValidator
from compliance import ComplianceChecker
from scoring import HookScorer


# ==================== 全局配置 ====================
# API 配置（回退到 workflow_ref.py 中的默认值）
DEFAULT_API_URL = "https://ark.cn-beijing.volces.com/api/v3/chat/completions"
DEFAULT_API_KEY = "0b831e0f-e0b2-43ac-ae06-776136a2c1ef"
DEFAULT_MODEL_NAME = "doubao-seed-2-0-lite-260215"

# 生成配置
GENERATE_COUNT = 10
MAX_WORKERS = 3  # 并发数
REQUEST_INTERVAL = 2  # 请求间隔（秒）

# 路径配置
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
HISTORY_DIR = os.path.join(BASE_DIR, "history")
os.makedirs(HISTORY_DIR, exist_ok=True)


# ==================== 产品目录到产品ID的映射 ====================
PRODUCT_DIR_TO_ID = {
    "7901_donlim_whole_house": "7901",
    "7902_donlim_steam_glove": "7902",
}


# ==================== 产品管理器 ====================
class ProductManager:
    """产品管理器 - 扫描和管理产品配置"""
    
    def __init__(self):
        self.products_dir = os.path.join(BASE_DIR, "products")
        self.products = {}
        self._scan_products()
    
    def _scan_products(self):
        """扫描 products 目录下的所有产品"""
        if not os.path.exists(self.products_dir):
            print(f"[警告] 产品目录不存在: {self.products_dir}")
            return
        
        for product_dir in os.listdir(self.products_dir):
            product_path = os.path.join(self.products_dir, product_dir)
            if not os.path.isdir(product_path):
                continue
            
            config_path = os.path.join(product_path, "config.py")
            if os.path.exists(config_path):
                try:
                    # 动态加载配置
                    spec = importlib.util.spec_from_file_location(
                        f"config_{product_dir}", config_path
                    )
                    module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(module)
                    
                    # 映射产品ID
                    product_id = PRODUCT_DIR_TO_ID.get(product_dir, product_dir)
                    
                    self.products[product_id] = {
                        "path": product_path,
                        "config": module,
                        "name": getattr(module, "PRODUCT_NAMES", [product_id])[0]
                    }
                    # 同时支持目录名作为别名
                    self.products[product_dir] = self.products[product_id]
                    print(f"[产品加载] {product_id}: {self.products[product_id]['name']}")
                except Exception as e:
                    print(f"[错误] 加载产品 {product_dir} 配置失败: {str(e)}")
    
    def list_products(self) -> List[Tuple[str, str]]:
        """列出所有可用产品"""
        # 去重，只显示短ID
        seen = set()
        result = []
        for pid, info in self.products.items():
            if pid not in seen and pid in PRODUCT_DIR_TO_ID.values():
                result.append((pid, info["name"]))
                seen.add(pid)
        return result
    
    def get_product_config(self, product_id: str):
        """获取产品配置"""
        if product_id not in self.products:
            raise ValueError(f"不支持的产品ID: {product_id}")
        return self.products[product_id]["config"]
    
    def get_product_path(self, product_id: str) -> str:
        """获取产品目录路径"""
        if product_id not in self.products:
            raise ValueError(f"不支持的产品ID: {product_id}")
        return self.products[product_id]["path"]


# ==================== 脚本生成器 ====================
class ScriptGenerator:
    """核心脚本生成器"""
    
    def __init__(self, product_id: str, llm_provider: Optional[LLMProvider] = None):
        """
        初始化生成器
        
        Args:
            product_id: 产品ID
            llm_provider: LLM供应商实例（可选）
        """
        self.product_manager = ProductManager()
        self.product_id = product_id
        self.product_config = self.product_manager.get_product_config(product_id)
        self.product_path = self.product_manager.get_product_path(product_id)
        
        # 初始化 LLM 供应商
        self.llm = llm_provider or LLMProvider()
        if not self.llm.is_available():
            # 使用默认配置
            print("[LLM] 使用默认配置...")
            self.llm._setup_provider("volcengine", DEFAULT_API_KEY)
            self.llm.model_name = DEFAULT_MODEL_NAME
            self.llm.api_url = DEFAULT_API_URL
        
        # 初始化各模块
        self._init_modules()
        
        # 版本列表和生成结果
        self.version_list = []
        self.generated_scripts = {}
    
    def _init_modules(self):
        """初始化各功能模块"""
        # 骨架解析器
        original_script_path = os.path.join(self.product_path, "original_script.txt")
        self.skeleton_parser = SkeletonParser(original_script_path, self.product_id)
        
        # 校验器（待骨架解析后初始化）
        self.validator = None
        
        # 合规检查器
        compliance_words_path = os.path.join(self.product_path, "compliance_words.py")
        custom_words = {}
        if os.path.exists(compliance_words_path):
            try:
                spec = importlib.util.spec_from_file_location(
                    "compliance_words", compliance_words_path
                )
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                custom_words = getattr(module, "CUSTOM_VIOLATION_WORDS", {})
            except Exception as e:
                print(f"[合规] 加载自定义词汇失败: {str(e)}")
        
        self.compliance_checker = ComplianceChecker()
        if custom_words:
            self.compliance_checker.load_custom_words(custom_words)
        
        # 钩子评分器
        hooks_library_path = os.path.join(self.product_path, "hooks_library.json")
        self.hook_scorer = HookScorer(hooks_library_path)
    
    def parse_skeleton(self, force: bool = False) -> Dict[str, Any]:
        """解析原始文案骨架"""
        print(f"[骨架解析] 正在解析原始文案...")
        skeleton = self.skeleton_parser.parse(force_reparse=force)
        
        # 初始化校验器
        self.validator = ScriptValidator(self.skeleton_parser)
        
        print(f"[骨架解析] 完成，共 {skeleton.get('total_paragraphs', 0)} 个段落")
        return skeleton
    
    def generate_version_list(self) -> List[Dict[str, Any]]:
        """生成10组人群/场景/情绪版本列表"""
        print("\n" + "="*60)
        print("[第一步] 生成版本列表")
        print("="*60)
        
        # 确保骨架已解析
        if not self.skeleton_parser.skeleton:
            self.parse_skeleton()
        
        # 构建提示词
        target_audiences = getattr(self.product_config, "TARGET_AUDIENCES", [])
        high_freq_scenes = getattr(self.product_config, "HIGH_FREQUENCY_SCENES", [])
        
        prompt = f"""你是顶级短视频编导，请按照以下要求生成{GENERATE_COUNT}个不同的短视频脚本版本参数。

要求：
1、每个版本必须包含：情绪变化、人群变化、场景变化、全新的前3秒钩子
2、严格避免重复表达，每个版本的情绪、人群、场景、钩子都不能重复
3、目标人群必须从以下列表中选择：{target_audiences}
4、场景必须从以下列表中选择或合理扩展：{high_freq_scenes}
5、情绪必须是短视频带货常用的情绪：怀旧、吐槽、焦虑、轻奢、气愤、科普、暖心、猎奇、崩溃、紧迫、凡尔赛、安心
6、前3秒钩子必须有冲击力，符合短视频爆款逻辑，直接戳中对应人群的痛点
7、输出格式必须是纯JSON数组，不要任何其他文字、解释、markdown格式
8、每个元素的字段必须严格是：title、emotion、audience、scene、hook
9、title格式必须是："版本X｜情绪+人群+场景"

产品信息：{self.product_config.PRODUCT_NAMES[0]}

示例格式：
[
    {{
        "title": "版本1｜怀旧感慨+中年主妇+年终全屋大扫除",
        "emotion": "怀旧感慨",
        "audience": "中年主妇",
        "scene": "年终全屋深度大扫除",
        "hook": "20年前大扫除全家累到瘫，现在1台机器就搞定！"
    }}
]
"""
        
        # 调用 LLM
        print("[版本生成] 正在调用LLM生成版本列表...")
        try:
            response = self.llm.call(prompt, temperature=0.7, max_tokens=3000, json_mode=True)
            
            # 解析 JSON
            content = response.strip()
            if content.startswith("```"):
                content = content.split("```")[1]
                if content.startswith("json"):
                    content = content[4:]
            
            self.version_list = json.loads(content.strip())
            
            if not isinstance(self.version_list, list) or len(self.version_list) == 0:
                raise Exception("生成的版本列表格式错误")
            
            # 验证必需字段
            required_fields = ["title", "emotion", "audience", "scene", "hook"]
            for i, v in enumerate(self.version_list):
                for field in required_fields:
                    if field not in v:
                        raise Exception(f"第{i+1}个版本缺少必需字段: {field}")
            
            print(f"[版本生成] 成功生成 {len(self.version_list)} 个版本\n")
            
            # 显示版本列表
            for i, v in enumerate(self.version_list, 1):
                print(f"  版本{i}：{v['title']}")
                print(f"        人群: {v['audience']} | 场景: {v['scene']} | 情绪: {v['emotion']}")
            
            return self.version_list
            
        except Exception as e:
            print(f"[版本生成] 失败: {str(e)}")
            raise
    
    def _generate_single_script(self, version: Dict[str, Any], idx: int) -> Dict[str, Any]:
        """
        生成单个脚本（内部方法，供并行调用）
        
        Returns:
            {
                "version": 版本信息,
                "script": 生成的脚本内容,
                "validation": 校验结果,
                "compliance": 合规结果,
                "hook_score": 钩子评分
            }
        """
        version_title = version.get("title", f"版本{idx}")
        
        try:
            print(f"[生成] 正在生成第{idx}版：{version_title}")
            
            # 读取原始骨架
            origin_skeleton = self.skeleton_parser.original_content
            
            # 构建生成提示词
            prompt = f"""【核心铁律（违反即不合格）】
1、100%保留原版文案的所有结构、句式、语气、段落顺序和口语化表达，骨架丝毫不改
2、只替换：场景、痛点、产品细节、人群适配内容，不删、不改、不增原文任何句式
3、全程使用{self.product_config.PRODUCT_NAMES[0]}的固定参数，禁止编造任何产品信息
4、仿写原文风格：促销部分要简洁自然，只选1-2个核心卖点提及，不要堆砌所有卖点。参考原文风格："关键是今天XX为了迎接XX，直接给价格打到了XX，再给你拍一发X，喜欢的朋友赶紧来XX吧"
5、促销话术从以下固定内容中只选1-2个用，严禁全部堆砌：
   - 价格选一个：一字开头/直降福利/地板价/冰点价
   - 套餐：拍1发17
   - 赠品选一个：全套专用刷头/加长杆配件/专用清洁液
   - 保障选一个：七天无理由/全国联保/正品保障
   - 稀缺性选一个：工厂限量/限时福利/库存见底
   - 行动指令选一个：点击进直播间/赶紧冲/闭眼入/手慢无
6、开头前3秒钩子固定使用：{version['hook']}
7、目标人群：{version['audience']}，整体情绪：{version['emotion']}，核心场景：{version['scene']}
8、输出完整的短视频口播文案，风格接地气，符合带货节奏，促销部分要简洁有力

【原版固定骨架】
{origin_skeleton}

【固定产品卖点（仅参考，不要全部堆砌）】
{getattr(self.product_config, 'CORE_SELLING_POINTS', [])}

【固定核心痛点（仅参考）】
{getattr(self.product_config, 'CORE_PAIN_POINTS', [])}
"""
            
            # 调用 LLM 生成
            script = self.llm.call(prompt, temperature=0.3, max_tokens=3000)
            
            # 结构校验
            validation_result = {}
            if self.validator:
                validation_result = self.validator.validate(script)
            
            # 合规检查
            compliance_result = self.compliance_checker.check(script)
            
            # 钩子评分
            hook_score_result = self.hook_scorer.score_hook(
                version["hook"],
                version["audience"],
                version["scene"],
                version.get("emotion")
            )
            
            result = {
                "version": version,
                "script": script,
                "validation": validation_result,
                "compliance": compliance_result,
                "hook_score": hook_score_result,
                "status": "success"
            }
            
            print(f"[完成] 第{idx}版：{version_title} - 钩子评分: {hook_score_result.get('total_score', 'N/A')}")
            
            return result
            
        except Exception as e:
            print(f"[错误] 第{idx}版生成失败: {str(e)}")
            return {
                "version": version,
                "script": None,
                "error": str(e),
                "status": "failed"
            }
    
    def generate_all_scripts(self, version_indices: Optional[List[int]] = None) -> Dict[str, Any]:
        """
        并行生成所有或指定版本的脚本
        
        Args:
            version_indices: 要生成的版本索引列表（1-based），None表示全部
            
        Returns:
            生成结果字典
        """
        print("\n" + "="*60)
        print("[第二步] 生成仿写脚本")
        print("="*60)
        
        if not self.version_list:
            self.generate_version_list()
        
        # 选择要生成的版本
        if version_indices:
            versions_to_generate = [self.version_list[i-1] for i in version_indices if 1 <= i <= len(self.version_list)]
        else:
            versions_to_generate = self.version_list
        
        print(f"[并行生成] 将生成 {len(versions_to_generate)} 个版本（并发数: {MAX_WORKERS}，间隔: {REQUEST_INTERVAL}s）\n")
        
        # 并行生成
        results = {}
        with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
            futures = {
                executor.submit(
                    self._generate_single_script, 
                    version, 
                    self.version_list.index(version) + 1
                ): idx 
                for idx, version in enumerate(versions_to_generate, 1)
            }
            
            for future in as_completed(futures):
                idx = futures[future]
                try:
                    result = future.result()
                    version_title = result.get("version", {}).get("title", f"版本{idx}")
                    results[version_title] = result
                except Exception as e:
                    print(f"[错误] 版本 {idx} 执行异常: {str(e)}")
                    results[f"版本{idx}"] = {"status": "failed", "error": str(e)}
                
                # 请求间隔
                time.sleep(REQUEST_INTERVAL)
        
        self.generated_scripts = results
        return results
    
    def save_results(self, results: Dict[str, Any], run_id: str = None) -> str:
        """
        保存生成结果到 history 目录
        
        Returns:
            保存路径
        """
        if run_id is None:
            run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        run_dir = os.path.join(HISTORY_DIR, run_id)
        os.makedirs(run_dir, exist_ok=True)
        
        # 保存版本列表
        version_list_path = os.path.join(run_dir, "version_list.json")
        with open(version_list_path, "w", encoding="utf-8") as f:
            json.dump(self.version_list, f, ensure_ascii=False, indent=2)
        
        # 保存每个版本的脚本
        all_scripts = []
        for version_title, result in results.items():
            version_num = version_title.split("｜")[0] if "｜" in version_title else version_title
            script_filename = f"{version_num}.txt"
            script_path = os.path.join(run_dir, script_filename)
            
            script_content = result.get("script", "")
            if script_content:
                with open(script_path, "w", encoding="utf-8") as f:
                    f.write(f"版本：{result['version'].get('title', version_title)}\n")
                    f.write(f"人群：{result['version'].get('audience', 'N/A')}\n")
                    f.write(f"场景：{result['version'].get('scene', 'N/A')}\n")
                    f.write(f"情绪：{result['version'].get('emotion', 'N/A')}\n")
                    f.write(f"钩子：{result['version'].get('hook', 'N/A')}\n")
                    f.write("-" * 40 + "\n\n")
                    f.write(script_content)
                
                # 保存详细报告
                report_filename = f"{version_num}_report.json"
                report_path = os.path.join(run_dir, report_filename)
                with open(report_path, "w", encoding="utf-8") as f:
                    json.dump({
                        "version": result["version"],
                        "validation": result.get("validation", {}),
                        "compliance": result.get("compliance", {}),
                        "hook_score": result.get("hook_score", {})
                    }, f, ensure_ascii=False, indent=2)
            
            all_scripts.append({
                "title": version_title,
                "script": script_content,
                "path": script_path,
                "status": result.get("status", "unknown")
            })
        
        # 保存汇总报告
        summary = {
            "run_id": run_id,
            "timestamp": datetime.now().isoformat(),
            "product_id": self.product_id,
            "product_name": self.product_config.PRODUCT_NAMES[0],
            "total_versions": len(results),
            "successful": sum(1 for r in results.values() if r.get("status") == "success"),
            "failed": sum(1 for r in results.values() if r.get("status") != "success"),
            "scripts": all_scripts
        }
        
        summary_path = os.path.join(run_dir, "summary.json")
        with open(summary_path, "w", encoding="utf-8") as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)
        
        # 生成 Markdown 汇总
        md_path = os.path.join(run_dir, "all_scripts.md")
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(f"# 短视频脚本生成结果\n\n")
            f.write(f"**产品**: {self.product_config.PRODUCT_NAMES[0]}\n")
            f.write(f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"**版本数量**: {len(results)}\n\n")
            f.write("---\n\n")
            
            for version_title, result in results.items():
                if result.get("script"):
                    version_info = result.get("version", {})
                    hook_score = result.get("hook_score", {})
                    
                    f.write(f"## {version_title}\n\n")
                    f.write(f"**人群**: {version_info.get('audience', 'N/A')} | ")
                    f.write(f"**场景**: {version_info.get('scene', 'N/A')} | ")
                    f.write(f"**情绪**: {version_info.get('emotion', 'N/A')}\n\n")
                    f.write(f"**钩子**: {version_info.get('hook', 'N/A')}\n\n")
                    f.write(f"**钩子评分**: {hook_score.get('total_score', 'N/A')}\n\n")
                    f.write("**脚本内容**:\n\n")
                    f.write("```\n")
                    f.write(result["script"])
                    f.write("\n```\n\n")
                    f.write("---\n\n")
        
        print(f"\n[保存] 结果已保存到: {run_dir}")
        return run_dir
    
    def get_all_scripts_content(self) -> List[Dict[str, str]]:
        """获取所有生成脚本的内容"""
        results = []
        for version_title, result in self.generated_scripts.items():
            if result.get("script"):
                results.append({
                    "title": version_title,
                    "version": result.get("version", {}),
                    "script": result.get("script", ""),
                    "hook_score": result.get("hook_score", {})
                })
        return results


# ==================== CLI 交互式界面 ====================
def print_banner():
    """打印横幅"""
    print("\n" + "="*60)
    print("   🎬 短视频脚本生成器 v2.0")
    print("="*60)


def print_menu():
    """打印菜单"""
    print("\n📋 主菜单：")
    print("  1. 生成脚本（新品尝鲜模式）")
    print("  2. 生成脚本（指定版本）")
    print("  3. 查看历史生成")
    print("  4. 退出")


def list_history():
    """列出历史生成记录"""
    if not os.path.exists(HISTORY_DIR):
        print("[历史] 暂无生成记录")
        return
    
    runs = sorted(os.listdir(HISTORY_DIR), reverse=True)
    if not runs:
        print("[历史] 暂无生成记录")
        return
    
    print("\n📚 历史生成记录：")
    for run_id in runs[:10]:  # 显示最近10条
        run_path = os.path.join(HISTORY_DIR, run_id)
        summary_path = os.path.join(run_path, "summary.json")
        
        if os.path.exists(summary_path):
            with open(summary_path, "r", encoding="utf-8") as f:
                summary = json.load(f)
            timestamp = summary.get("timestamp", run_id)
            product = summary.get("product_name", "未知")
            total = summary.get("total_versions", 0)
            success = summary.get("successful", 0)
            print(f"  [{run_id}] {timestamp[:19]} | {product} | {success}/{total} 成功")
        else:
            print(f"  [{run_id}] (无汇总信息)")


def run_generate(product_manager: ProductManager, version_indices: List[int] = None):
    """运行生成流程"""
    # 选择产品
    products = product_manager.list_products()
    if not products:
        print("[错误] 没有可用产品")
        return None
    
    print("\n📦 可用产品：")
    for pid, name in products:
        print(f"  {pid}: {name}")
    
    product_id = input("\n请选择产品ID: ").strip()
    if not product_id:
        print("[取消] 操作已取消")
        return None
    
    if product_id not in [p[0] for p in products]:
        print(f"[错误] 无效的产品ID: {product_id}")
        return None
    
    # 创建生成器
    generator = ScriptGenerator(product_id)
    
    # 解析骨架
    generator.parse_skeleton()
    
    # 生成版本列表
    generator.generate_version_list()
    
    # 如果指定了版本索引，直接生成
    if version_indices:
        results = generator.generate_all_scripts(version_indices)
    else:
        # 选择要生成的版本
        print("\n🎯 请选择要生成的版本（输入数字，用逗号分隔，如 1,3,5 或输入 all 全部生成）:")
        choice = input("> ").strip().lower()
        
        if choice == "all":
            results = generator.generate_all_scripts()
        else:
            try:
                indices = [int(x.strip()) for x in choice.split(",")]
                results = generator.generate_all_scripts(indices)
            except ValueError:
                print("[错误] 无效的输入，将生成全部版本")
                results = generator.generate_all_scripts()
    
    # 保存结果
    run_dir = generator.save_results(results)
    
    # 显示结果摘要
    print("\n" + "="*60)
    print("📊 生成结果摘要")
    print("="*60)
    
    success_count = sum(1 for r in results.values() if r.get("status") == "success")
    print(f"成功: {success_count}/{len(results)}")
    
    print("\n📜 生成的脚本：")
    for version_title, result in results.items():
        status = "✅" if result.get("status") == "success" else "❌"
        hook_score = result.get("hook_score", {}).get("total_score", "N/A")
        print(f"  {status} {version_title} | 钩子评分: {hook_score}")
    
    print(f"\n💾 保存位置: {run_dir}")
    
    return generator


def main():
    """主入口"""
    print_banner()
    
    # 初始化产品管理器
    product_manager = ProductManager()
    
    if not product_manager.list_products():
        print("[错误] 没有找到任何产品配置")
        return
    
    while True:
        print_menu()
        choice = input("\n请输入选项: ").strip()
        
        if choice == "1":
            # 新品尝鲜模式 - 全部生成
            run_generate(product_manager)
        elif choice == "2":
            # 指定版本生成
            print("\n请输入要生成的版本号（用逗号分隔，如 1,3,5）:")
            indices_input = input("> ").strip()
            try:
                indices = [int(x.strip()) for x in indices_input.split(",")]
                run_generate(product_manager, indices)
            except ValueError:
                print("[错误] 无效的版本号")
        elif choice == "3":
            list_history()
        elif choice == "4":
            print("\n👋 再见！")
            break
        else:
            print("[提示] 无效的选项，请重新输入")


# ==================== 直接运行模式 ====================
def run_direct(product_id: str = "7902", version_indices: List[int] = None):
    """
    直接运行模式（无人值守调用）
    
    Args:
        product_id: 产品ID
        version_indices: 要生成的版本索引，None表示全部
    """
    print_banner()
    
    product_manager = ProductManager()
    generator = run_generate(product_manager, version_indices)
    
    if generator:
        return generator.get_all_scripts_content()
    return []


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="短视频脚本生成器")
    parser.add_argument("--product", "-p", default="7902", help="产品ID")
    parser.add_argument("--versions", "-v", type=str, help="版本号，逗号分隔，如 1,3,5")
    parser.add_argument("--all", "-a", action="store_true", help="生成全部版本")
    args = parser.parse_args()
    
    version_indices = None
    if args.versions:
        try:
            version_indices = [int(x.strip()) for x in args.versions.split(",")]
        except ValueError:
            print("[错误] 无效的版本号格式")
            sys.exit(1)
    
    # 运行
    if args.all:
        version_indices = None  # 全部生成
    
    scripts = run_direct(args.product, version_indices)
    
    print("\n" + "="*60)
    print("🎉 全部生成完成！")
    print("="*60)
