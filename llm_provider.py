# -*- coding: utf-8 -*-
"""
LLM 多供应商自动选择模块
支持：火山引擎 Responses API、Chat Completions API、OpenAI兼容接口
自动检测环境变量选择可用供应商
"""

import os
import json
import time
import requests
from typing import Optional, Dict, Any

# ==================== 供应商配置 ====================
PROVIDERS = {
    "volcengine_responses": {
        "name": "火山引擎-Responses API(豆包)",
        "api_url": "https://ark.cn-beijing.volces.com/api/v3/responses",
        "env_key": "VOLC_API_KEY",
        "default_model": "doubao-seed-2.0-pro-260215",
        "api_type": "responses",  # Responses API 格式
        "headers": lambda key: {
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json"
        }
    },
    "volcengine_chat": {
        "name": "火山引擎-Chat API(豆包)",
        "api_url": "https://ark.cn-beijing.volces.com/api/v3/chat/completions",
        "env_key": "VOLC_CHAT_API_KEY",
        "default_model": "doubao-seed-2.0-pro-260215",
        "api_type": "chat",  # Chat Completions API 格式
        "headers": lambda key: {
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json"
        }
    },
    "dashscope": {
        "name": "通义千问",
        "api_url": "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions",
        "env_key": "DASHSCOPE_API_KEY",
        "default_model": "qwen-plus",
        "api_type": "chat",
        "headers": lambda key: {
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json"
        }
    },
    "openai": {
        "name": "OpenAI兼容接口",
        "api_url": None,
        "env_key": "OPENAI_API_KEY",
        "default_model": "gpt-4o-mini",
        "api_type": "chat",
        "headers": lambda key: {
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json"
        }
    }
}

# 默认配置（用户提供的火山引擎 Chat Completions API）
DEFAULT_API_URL = "https://ark.cn-beijing.volces.com/api/v3/chat/completions"
DEFAULT_API_KEY = "ark-b39db1ec-5b30-4bca-ac06-d12d4e92bef6-6fe67"
DEFAULT_MODEL_NAME = "doubao-seed-2-0-pro-260215"


class LLMProvider:
    """LLM 供应商管理器"""
    
    def __init__(self):
        self.provider_name = None
        self.provider_config = None
        self.api_key = None
        self.api_url = None
        self.model_name = None
        self.api_type = None  # "responses" 或 "chat"
        self._initialize()
    
    def _initialize(self):
        """初始化：自动检测可用供应商"""
        # 1. 优先检查火山引擎 Responses API
        api_key = os.environ.get("VOLC_API_KEY")
        if api_key:
            self._setup_provider("volcengine_responses", api_key)
            return
        
        # 2. 检查火山引擎 Chat API
        api_key = os.environ.get("VOLC_CHAT_API_KEY")
        if api_key:
            self._setup_provider("volcengine_chat", api_key)
            return
        
        # 3. 检查通义千问
        api_key = os.environ.get("DASHSCOPE_API_KEY")
        if api_key:
            self._setup_provider("dashscope", api_key)
            return
        
        # 4. 检查OpenAI
        api_key = os.environ.get("OPENAI_API_KEY")
        if api_key:
            base_url = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1")
            self._setup_provider("openai", api_key, custom_url=f"{base_url}/chat/completions")
            return
        
        # 5. 使用默认配置（火山引擎 Chat Completions API）
        print("[LLM] 未检测到环境变量，使用默认火山引擎配置...")
        self.provider_name = "volcengine_chat"
        self.provider_config = PROVIDERS["volcengine_chat"]
        self.api_key = DEFAULT_API_KEY
        self.api_url = DEFAULT_API_URL
        self.model_name = DEFAULT_MODEL_NAME
        self.api_type = "chat"
    
    def _setup_provider(self, provider_id: str, api_key: str, custom_url: str = None):
        """设置供应商"""
        config = PROVIDERS[provider_id]
        self.provider_name = provider_id
        self.provider_config = config
        self.api_key = api_key
        self.model_name = os.environ.get("LLM_MODEL") or config["default_model"]
        self.api_type = config.get("api_type", "chat")
        
        if custom_url:
            self.api_url = custom_url
        else:
            self.api_url = config["api_url"]
    
    def is_available(self) -> bool:
        """检查是否已配置可用供应商"""
        return self.provider_name is not None and self.api_key is not None
    
    def get_provider_info(self) -> Dict[str, str]:
        """获取当前供应商信息"""
        if not self.is_available():
            return {
                "status": "未配置",
                "available_providers": "请设置环境变量: VOLC_API_KEY / DASHSCOPE_API_KEY / OPENAI_API_KEY"
            }
        
        return {
            "status": "已配置",
            "provider": self.provider_config["name"] if self.provider_config else "默认配置",
            "model": self.model_name,
            "api_url": self.api_url,
            "api_type": self.api_type
        }
    
    def configure_interactive(self, provider: str, api_key: str, model: str = None):
        """交互式配置供应商"""
        if provider not in PROVIDERS:
            raise ValueError(f"不支持的供应商: {provider}，可选: {list(PROVIDERS.keys())}")
        
        self._setup_provider(provider, api_key)
        
        if model:
            self.model_name = model
        
        # 设置环境变量以便后续使用
        config = PROVIDERS[provider]
        os.environ[config["env_key"]] = api_key
    
    def call(self, prompt: str, temperature: float = 0.7, max_tokens: int = 2000, 
             system_prompt: str = None, json_mode: bool = False) -> str:
        """
        调用LLM生成内容
        
        Args:
            prompt: 用户提示词
            temperature: 温度参数 (0-1)，越低越确定性
            max_tokens: 最大生成token数
            system_prompt: 系统提示词（可选）
            json_mode: 是否要求JSON输出
            
        Returns:
            LLM生成的文本内容
        """
        if not self.is_available():
            raise RuntimeError("LLM供应商未配置，请先配置API Key")
        
        if self.api_type == "responses":
            return self._call_responses_api(prompt, temperature, max_tokens, system_prompt, json_mode)
        else:
            return self._call_chat_api(prompt, temperature, max_tokens, system_prompt, json_mode)
    
    def call_with_retry(self, prompt: str, temperature: float = 0.7, max_tokens: int = 2000,
                        system_prompt: str = None, max_retries: int = 3, base_delay: float = 1.0) -> str:
        """
        带重试机制的LLM调用
        
        Args:
            prompt: 用户提示词
            temperature: 温度参数
            max_tokens: 最大生成token数
            system_prompt: 系统提示词（可选）
            max_retries: 最大重试次数
            base_delay: 基础延迟时间（秒），每次重试延迟递增
            
        Returns:
            LLM生成的文本内容
            
        Raises:
            最后一次失败的异常
        """
        last_error = None
        
        for attempt in range(max_retries + 1):
            try:
                return self.call(prompt, temperature, max_tokens, system_prompt, json_mode=False)
            except Exception as e:
                last_error = e
                
                if attempt < max_retries:
                    # 递增延迟: 1s, 2s, 4s, 8s...
                    delay = base_delay * (2 ** attempt)
                    print(f"[LLM] 请求失败 (尝试 {attempt + 1}/{max_retries + 1}): {str(e)}")
                    print(f"[LLM] {delay:.1f}秒后重试...")
                    time.sleep(delay)
                else:
                    print(f"[LLM] 重试次数用尽，最终错误: {str(e)}")
        
        # 所有重试都失败
        raise last_error
    
    def _call_responses_api(self, prompt: str, temperature: float, max_tokens: int,
                             system_prompt: str = None, json_mode: bool = False) -> str:
        """调用 Responses API（火山引擎新版接口）"""
        # 构建 input
        input_messages = []
        if system_prompt:
            input_messages.append({"role": "system", "content": system_prompt})
        input_messages.append({"role": "user", "content": prompt})
        
        data = {
            "model": self.model_name,
            "input": input_messages,
            "temperature": temperature,
        }
        
        # Responses API 用 max_output_tokens
        if max_tokens:
            data["max_output_tokens"] = max_tokens
        
        if json_mode:
            data["text"] = {"format": {"type": "json_object"}}
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        try:
            response = requests.post(
                self.api_url,
                headers=headers,
                json=data,
                timeout=300
            )
            response.raise_for_status()
            result = response.json()
            
            # 检查错误
            if "error" in result:
                err_msg = result["error"].get("message", str(result["error"]))
                raise Exception(f"API返回错误: {err_msg}")
            
            # Responses API 返回格式: output -> [{type: "message", content: [{type: "output_text", text: "..."}]}]
            content = self._extract_responses_content(result)
            return content
            
        except requests.exceptions.RequestException as e:
            raise RuntimeError(f"API请求失败: {str(e)}")
        except json.JSONDecodeError as e:
            raise RuntimeError(f"JSON解析失败: {str(e)}")
    
    def _extract_responses_content(self, result: dict) -> str:
        """从 Responses API 返回结果中提取文本内容"""
        # 格式1: output 数组
        if "output" in result:
            output = result["output"]
            if isinstance(output, list):
                for item in output:
                    if item.get("type") == "message":
                        content_list = item.get("content", [])
                        for c in content_list:
                            if c.get("type") == "output_text":
                                return c.get("text", "").strip()
                    # 有些返回直接就是 content 数组
                    if "content" in item and isinstance(item["content"], list):
                        for c in item["content"]:
                            if isinstance(c, dict) and c.get("type") == "output_text":
                                return c.get("text", "").strip()
                            elif isinstance(c, dict) and "text" in c:
                                return c.get("text", "").strip()
            elif isinstance(output, dict):
                # 可能直接是 message 对象
                content_list = output.get("content", [])
                for c in content_list:
                    if isinstance(c, dict):
                        if c.get("type") == "output_text":
                            return c.get("text", "").strip()
                        if "text" in c:
                            return c.get("text", "").strip()
        
        # 格式2: 直接有 choices（兼容某些实现）
        if "choices" in result and result["choices"]:
            return result["choices"][0]["message"]["content"].strip()
        
        # 格式3: 直接有 content 字段
        if "content" in result:
            if isinstance(result["content"], str):
                return result["content"].strip()
            if isinstance(result["content"], list):
                for c in result["content"]:
                    if isinstance(c, dict) and "text" in c:
                        return c["text"].strip()
        
        # 调试：打印实际返回结构
        print(f"[LLM] 未识别的返回格式，完整返回: {json.dumps(result, ensure_ascii=False)[:500]}")
        raise Exception(f"无法从API返回中提取内容，返回格式: {list(result.keys())}")
    
    def _call_chat_api(self, prompt: str, temperature: float, max_tokens: int,
                        system_prompt: str = None, json_mode: bool = False) -> str:
        """调用 Chat Completions API（传统接口）"""
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        data = {
            "model": self.model_name,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens
        }
        
        # json_mode 暂不使用（模型不支持 response_format）
        # if json_mode:
        #     data["response_format"] = {"type": "json_object"}
        
        headers = self.provider_config["headers"](self.api_key) if self.provider_config else {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        try:
            response = requests.post(
                self.api_url,
                headers=headers,
                json=data,
                timeout=300
            )
            response.raise_for_status()
            result = response.json()
            
            if "error" in result:
                raise Exception(f"API返回错误: {result['error'].get('message', '未知错误')}")
            
            if "choices" not in result or not result["choices"]:
                raise Exception(f"API返回格式错误: {list(result.keys())}")
            
            content = result["choices"][0]["message"]["content"].strip()
            return content
            
        except requests.exceptions.RequestException as e:
            raise RuntimeError(f"API请求失败: {str(e)}")
        except json.JSONDecodeError as e:
            raise RuntimeError(f"JSON解析失败: {str(e)}")
    
    def call_json(self, prompt: str, temperature: float = 0.7, 
                  max_tokens: int = 2000, system_prompt: str = None) -> Any:
        """
        调用LLM并返回解析后的JSON对象
        不使用 response_format，让 LLM 自由输出后解析
        
        Returns:
            解析后的Python对象（dict或list）
        """
        # 不使用 json_mode，避免某些模型不支持 response_format
        content = self.call(prompt, temperature, max_tokens, system_prompt, json_mode=False)
        return self._parse_json_response(content)
    
    def call_json_with_retry(self, prompt: str, temperature: float = 0.7,
                              max_tokens: int = 2000, system_prompt: str = None,
                              max_retries: int = 3, base_delay: float = 1.0) -> Any:
        """
        带重试机制的JSON调用
        
        Returns:
            解析后的Python对象（dict或list）
        """
        last_error = None
        
        for attempt in range(max_retries + 1):
            try:
                content = self.call(prompt, temperature, max_tokens, system_prompt, json_mode=False)
                return self._parse_json_response(content)
            except Exception as e:
                last_error = e
                
                if attempt < max_retries:
                    delay = base_delay * (2 ** attempt)
                    print(f"[LLM JSON] 解析失败 (尝试 {attempt + 1}/{max_retries + 1}): {str(e)}")
                    print(f"[LLM JSON] {delay:.1f}秒后重试...")
                    time.sleep(delay)
                else:
                    print(f"[LLM JSON] 重试次数用尽，最终错误: {str(e)}")
        
        raise last_error
    
    def _parse_json_response(self, content: str) -> Any:
        """解析LLM返回的JSON内容，兼容各种格式"""
        content = content.strip()
        
        # 清理可能的markdown代码块
        if content.startswith("```"):
            parts = content.split("```")
            for i, part in enumerate(parts):
                if i % 2 == 1:  # 代码块内容
                    part = part.strip()
                    if part.startswith("json"):
                        part = part[4:].strip()
                    try:
                        return json.loads(part)
                    except:
                        continue
        
        # 直接尝试解析
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            pass
        
        # 尝试在内容中查找JSON数组或对象
        import re
        
        # 查找JSON数组 [...]
        array_match = re.search(r'\[.*\]', content, re.DOTALL)
        if array_match:
            try:
                return json.loads(array_match.group())
            except:
                pass
        
        # 查找JSON对象 {...}
        obj_match = re.search(r'\{.*\}', content, re.DOTALL)
        if obj_match:
            try:
                return json.loads(obj_match.group())
            except:
                pass
        
        raise ValueError(f"无法解析JSON内容: {content[:200]}...")


# ==================== 全局实例 ====================
_llm_provider = None

def get_llm_provider() -> LLMProvider:
    """获取全局LLM实例"""
    global _llm_provider
    if _llm_provider is None:
        _llm_provider = LLMProvider()
    return _llm_provider

def call_llm(prompt: str, temperature: float = 0.7, max_tokens: int = 2000,
              system_prompt: str = None) -> str:
    """快捷调用函数"""
    return get_llm_provider().call(prompt, temperature, max_tokens, system_prompt)

def call_llm_json(prompt: str, temperature: float = 0.7, max_tokens: int = 2000,
                   system_prompt: str = None) -> Any:
    """快捷调用JSON解析函数"""
    return get_llm_provider().call_json(prompt, temperature, max_tokens, system_prompt)


# ==================== 兼容性导出 ====================
# 为 scoring.py 等模块提供向后兼容
def call_json(prompt: str, temperature: float = 0.3, max_tokens: int = 500) -> Any:
    """兼容性导出"""
    return call_llm_json(prompt, temperature, max_tokens)
