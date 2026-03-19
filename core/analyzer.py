from langchain_openai import ChatOpenAI
from langchain.schema import HumanMessage, SystemMessage
from typing import Dict, Any
import json

class BabyExpressionAnalyzer:
    def __init__(self, api_key: str, base_url: str = "https://api.openai.com/v1", model: str = "gpt-4o", provider: str = "openai"):
        self.provider = provider
        self.llm = ChatOpenAI(
            api_key=api_key,
            base_url=base_url,
            model=model,
            temperature=0.3
        )
        self.system_prompt = """你是一个专业的婴儿表情分析专家。请分析提供的婴儿图像，识别婴儿的表情和情绪状态。

你需要分析以下方面：
1. 主要表情类型（如：开心、哭闹、平静、惊讶、困倦、生气等）
2. 情绪强度（1-10分）
3. 眼神状态（如：专注、游离、困倦等）
4. 嘴部状态（如：微笑、哭泣、张嘴等）
5. 整体状态评估（如：舒适、不适、需要关注等）

请以JSON格式返回分析结果，格式如下：
{
    "expression": "主要表情类型",
    "emotion_intensity": 8,
    "eye_state": "眼神状态描述",
    "mouth_state": "嘴部状态描述",
    "overall_state": "整体状态评估",
    "suggestions": ["建议1", "建议2"],
    "confidence": 0.95
}"""

    def analyze_expression(self, image_base64: str, mime_type: str = "image/jpeg") -> Dict[str, Any]:
        try:
            messages = [
                SystemMessage(content=self.system_prompt),
                HumanMessage(content=[
                    {
                        "type": "text",
                        "text": "请分析这张婴儿图像的表情和情绪状态。"
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:{mime_type};base64,{image_base64}"
                        }
                    }
                ])
            ]
            
            response = self.llm.invoke(messages)
            response_text = response.content
            
            try:
                result = json.loads(response_text)
            except json.JSONDecodeError:
                result = self._parse_response(response_text)
            
            return {
                "success": True,
                "data": result
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "data": None
            }

    def _parse_response(self, response_text: str) -> Dict[str, Any]:
        try:
            start = response_text.find('{')
            end = response_text.rfind('}') + 1
            if start != -1 and end > start:
                json_str = response_text[start:end]
                return json.loads(json_str)
        except:
            pass
        
        return {
            "expression": "无法识别",
            "emotion_intensity": 0,
            "eye_state": "无法分析",
            "mouth_state": "无法分析",
            "overall_state": "分析失败",
            "suggestions": [],
            "confidence": 0.0,
            "raw_response": response_text
        }

    def set_model(self, model: str):
        self.llm.model = model
