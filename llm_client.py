import json
import re
from typing import Dict, Any, Optional
from langchain_community.llms import Ollama
from langchain_core.prompts import PromptTemplate
from config import Config


class JSONRecovery:
    @staticmethod
    def extract_json(text: str) -> Optional[str]:
        match = re.search(r'\{[\s\S]*\}', text)
        if match:
            return match.group(0)
        return None
    
    @staticmethod
    def fix_trailing_commas(json_str: str) -> str:
        json_str = re.sub(r',\s*}', '}', json_str)
        json_str = re.sub(r',\s*]', ']', json_str)
        return json_str
    
    @staticmethod
    def fix_unclosed_quotes(json_str: str) -> str:
        stack = []
        result = []
        escape = False
        
        for char in json_str:
            if escape:
                escape = False
                result.append(char)
                continue
            
            if char == '\\':
                escape = True
                result.append(char)
                continue
            
            if char == '"' and (not stack or stack[-1] == '"'):
                if stack and stack[-1] == '"':
                    stack.pop()
                else:
                    stack.append('"')
            result.append(char)
        
        while stack and stack[-1] == '"':
            result.append('"')
            stack.pop()
        
        return ''.join(result)
    
    @staticmethod
    def recover_partial_json(json_str: str) -> Optional[Dict[str, Any]]:
        result = {
            "potential_bugs": [],
            "performance_issues": [],
            "best_practices": [],
            "overall_score": 70,
            "summary": "JSON解析失败，使用默认结果"
        }
        
        score_match = re.search(r'"overall_score"\s*:\s*(\d+)', json_str)
        if score_match:
            result["overall_score"] = int(score_match.group(1))
        
        summary_match = re.search(r'"summary"\s*:\s*"([^"]{0,200})', json_str)
        if summary_match:
            result["summary"] = summary_match.group(1) + "..."
        
        return result


class LLMClient:
    def __init__(self, base_url: str = None, model: str = None):
        self.base_url = base_url or Config.OLLAMA_BASE_URL
        self.model = model or Config.LLM_MODEL
        self.llm = Ollama(
            base_url=self.base_url,
            model=self.model,
            temperature=Config.LLM_TEMPERATURE,
            timeout=Config.LLM_TIMEOUT,
            num_ctx=4096
        )
        self._init_prompts()
        self.json_recovery = JSONRecovery()
    
    def _init_prompts(self):
        self.code_review_prompt = PromptTemplate(
            input_variables=["code", "file_type", "function_name"],
            template="""你是一位资深代码审查专家。请分析以下{file_type}代码函数 {function_name}，并提供专业的代码质量评估。

待审查代码：
```
{code}
```

请严格按照以下JSON格式返回结果，只返回JSON字符串，不要包含其他任何文字、解释或markdown标记：
{{
  "potential_bugs": [
    {{
      "severity": "high|medium|low",
      "description": "问题描述",
      "line_hint": "可能的问题位置",
      "suggestion": "修复建议"
    }}
  ],
  "performance_issues": [
    {{
      "severity": "high|medium|low",
      "description": "性能问题描述",
      "suggestion": "优化建议"
    }}
  ],
  "best_practices": [
    {{
      "description": "建议描述",
      "reason": "为什么这是最佳实践"
    }}
  ],
  "overall_score": 85,
  "summary": "整体代码质量评价（50字以内）"
}}

重要：
1. 必须返回严格有效的JSON
2. 不要在JSON前后添加任何文字
3. 不要使用markdown代码块包裹JSON
4. 如果代码被截断了，仍然基于可见部分进行分析"""
        )
    
    def analyze_code(self, code: str, file_type: str, function_name: str) -> Optional[Dict[str, Any]]:
        try:
            code_snippet = code[:Config.MAX_CODE_LENGTH]
            if len(code) > Config.MAX_CODE_LENGTH:
                code_snippet += "\n# ... (代码过长，已截断) ..."
            
            prompt = self.code_review_prompt.format(
                code=code_snippet,
                file_type=file_type,
                function_name=function_name
            )
            
            try:
                response = self.llm.invoke(prompt)
            except Exception as e:
                if "context" in str(e).lower() or "length" in str(e).lower():
                    print(f"  上下文窗口溢出，尝试缩短代码...")
                    shorter_code = code_snippet[:int(Config.MAX_CODE_LENGTH * 0.5)]
                    prompt = self.code_review_prompt.format(
                        code=shorter_code + "\n# ... (代码已缩短)...",
                        file_type=file_type,
                        function_name=function_name
                    )
                    response = self.llm.invoke(prompt)
                else:
                    raise e
            
            return self._parse_json_response(response)
            
        except Exception as e:
            print(f"  LLM调用错误: {type(e).__name__}: {str(e)[:100]}...")
            return self._fallback_result(str(e))
    
    def _parse_json_response(self, response: str) -> Optional[Dict[str, Any]]:
        if not response:
            return self._fallback_result("空响应")
        
        response = response.strip()
        
        json_str = self._extract_json(response)
        if not json_str:
            print("  无法提取JSON，使用降级结果")
            return self._fallback_result("JSON提取失败")
        
        result = self._try_parse_json(json_str)
        if result:
            return self._validate_result(result)
        
        print("  JSON解析失败，使用降级结果")
        recovered = self.json_recovery.recover_partial_json(json_str)
        return self._validate_result(recovered)
    
    def _extract_json(self, response: str) -> Optional[str]:
        if response.startswith("```json"):
            response = response[7:]
        if response.startswith("```"):
            response = response[3:]
        if response.endswith("```"):
            response = response[:-3]
        
        response = response.strip()
        
        extracted = self.json_recovery.extract_json(response)
        if extracted:
            return extracted
        
        if response.startswith('{'):
            return response
        
        return None
    
    def _try_parse_json(self, json_str: str) -> Optional[Dict[str, Any]]:
        try:
            return json.loads(json_str)
        except json.JSONDecodeError:
            pass
        
        fixed = self.json_recovery.fix_trailing_commas(json_str)
        try:
            return json.loads(fixed)
        except json.JSONDecodeError:
            pass
        
        fixed = self.json_recovery.fix_unclosed_quotes(fixed)
        try:
            return json.loads(fixed)
        except json.JSONDecodeError:
            pass
        
        return None
    
    def _fallback_result(self, error_msg: str) -> Dict[str, Any]:
        return {
            "potential_bugs": [],
            "performance_issues": [],
            "best_practices": [],
            "overall_score": 70,
            "summary": f"自动分析暂时不可用: {error_msg[:50]}"
        }
    
    def _validate_result(self, result: Dict[str, Any]) -> Dict[str, Any]:
        required_fields = ["potential_bugs", "performance_issues", "best_practices", "overall_score", "summary"]
        for field in required_fields:
            if field not in result:
                if field in ["potential_bugs", "performance_issues", "best_practices"]:
                    result[field] = []
                elif field == "overall_score":
                    result[field] = 70
                elif field == "summary":
                    result[field] = "无法生成有效总结"
        
        for list_field in ["potential_bugs", "performance_issues", "best_practices"]:
            if not isinstance(result[list_field], list):
                result[list_field] = []
            else:
                validated_items = []
                for item in result[list_field]:
                    if isinstance(item, dict):
                        validated_items.append(item)
                result[list_field] = validated_items
        
        if not isinstance(result["overall_score"], (int, float)):
            try:
                result["overall_score"] = int(result["overall_score"])
            except (ValueError, TypeError):
                result["overall_score"] = 70
        
        result["overall_score"] = max(0, min(100, int(result["overall_score"])))
        
        if not isinstance(result.get("summary"), str):
            result["summary"] = "总结格式无效"
        
        return result
    
    def check_connection(self) -> bool:
        try:
            self.llm.invoke("Respond with just: OK")
            return True
        except Exception as e:
            print(f"连接测试失败: {e}")
            return False
