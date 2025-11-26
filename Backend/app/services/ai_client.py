"""
AI Client Factory - Hỗ trợ nhiều AI providers
"""
from typing import Protocol, List, Dict, Any, Optional
from abc import ABC, abstractmethod
import json
import httpx

from app.config import settings


class AIClientProtocol(Protocol):
    """Protocol định nghĩa interface cho AI clients"""
    
    async def extract_structured_data(
        self,
        prompt: str,
        model: Optional[str] = None,
        temperature: float = 0.2
    ) -> Dict[str, Any]:
        """Trích xuất dữ liệu có cấu trúc từ prompt"""
        ...
    
    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.7
    ) -> str:
        """Chat completion"""
        ...
    
    async def generate_embedding(
        self,
        text: str,
        model: Optional[str] = None
    ) -> List[float]:
        """Tạo embedding vector"""
        ...


class BaseAIClient(ABC):
    """Base class cho tất cả AI clients"""
    
    def __init__(self, api_key: str, default_model: str):
        self.api_key = api_key
        self.default_model = default_model
    
    @abstractmethod
    async def extract_structured_data(
        self,
        prompt: str,
        model: Optional[str] = None,
        temperature: float = 0.2,
        image_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """Trích xuất dữ liệu có cấu trúc từ prompt (và image nếu có)"""
        pass
    
    @abstractmethod
    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.7
    ) -> str:
        """Chat completion"""
        pass
    
    @abstractmethod
    async def generate_embedding(
        self,
        text: str,
        model: Optional[str] = None
    ) -> List[float]:
        """Tạo embedding vector"""
        pass
    
    def _parse_json_response(self, response_text: str) -> Dict[str, Any]:
        """Parse JSON từ response, xử lý markdown code blocks"""
        try:
            # Thử parse trực tiếp
            return json.loads(response_text)
        except json.JSONDecodeError:
            # Thử extract JSON từ markdown code block
            if "```json" in response_text:
                start = response_text.find("```json") + 7
                end = response_text.find("```", start)
                json_str = response_text[start:end].strip()
                return json.loads(json_str)
            elif "```" in response_text:
                start = response_text.find("```") + 3
                end = response_text.find("```", start)
                json_str = response_text[start:end].strip()
                return json.loads(json_str)
            else:
                raise ValueError(f"Không thể parse JSON từ response: {response_text[:200]}")


class OpenAIClient(BaseAIClient):
    """Client cho OpenAI GPT models"""
    
    def __init__(self, api_key: str, default_model: str = "gpt-4"):
        super().__init__(api_key, default_model)
        try:
            from openai import AsyncOpenAI
            self.client = AsyncOpenAI(api_key=api_key)
        except ImportError:
            raise ImportError("Cần cài đặt: pip install openai")
    
    async def extract_structured_data(
        self,
        prompt: str,
        model: Optional[str] = None,
        temperature: float = 0.2,
        image_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """Trích xuất dữ liệu có cấu trúc (hỗ trợ vision)"""
        messages = [{"role": "system", "content": "Bạn là trợ lý phân tích dữ liệu. Trả lời CHÍNH XÁC theo format JSON được yêu cầu."}]
        
        # Add image if provided (GPT-4V)
        if image_path:
            try:
                import base64
                from pathlib import Path
                img_path = Path(image_path)
                if img_path.exists():
                    with open(img_path, "rb") as f:
                        img_b64 = base64.b64encode(f.read()).decode()
                    messages.append({
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{img_b64}"}}
                        ]
                    })
                else:
                    messages.append({"role": "user", "content": prompt})
            except Exception:
                messages.append({"role": "user", "content": prompt})
        else:
            messages.append({"role": "user", "content": prompt})
        
        response = await self.client.chat.completions.create(
            model=model or self.default_model,
            messages=messages,
            temperature=temperature,
            response_format={"type": "json_object"}
        )
        
        content = response.choices[0].message.content
        return self._parse_json_response(content)
    
    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.7
    ) -> str:
        """Chat completion"""
        response = await self.client.chat.completions.create(
            model=model or self.default_model,
            messages=messages,
            temperature=temperature
        )
        return response.choices[0].message.content
    
    async def generate_embedding(
        self,
        text: str,
        model: Optional[str] = None
    ) -> List[float]:
        """Tạo embedding vector"""
        embedding_model = model or "text-embedding-ada-002"
        response = await self.client.embeddings.create(
            model=embedding_model,
            input=text
        )
        return response.data[0].embedding


class GeminiClient(BaseAIClient):
    """Client cho Google Gemini"""
    
    def __init__(self, api_key: str, default_model: str = "gemini-pro"):
        super().__init__(api_key, default_model)
        try:
            import google.generativeai as genai
            genai.configure(api_key=api_key)
            self.genai = genai
        except ImportError:
            raise ImportError("Cần cài đặt: pip install google-generativeai")
    
    async def extract_structured_data(
        self,
        prompt: str,
        model: Optional[str] = None,
        temperature: float = 0.2,
        image_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """Trích xuất dữ liệu có cấu trúc (hỗ trợ vision)"""
        model_instance = self.genai.GenerativeModel(model or self.default_model)
        
        generation_config = {
            "temperature": temperature
        }
        
        # Ensure prompt explicitly requests JSON format
        json_prompt = f"""{prompt}

IMPORTANT: Respond with valid JSON only, no other text."""
        
        # Build content array
        content_parts = [json_prompt]
        
        # Add image if provided (Gemini Vision)
        if image_path:
            try:
                from pathlib import Path
                from PIL import Image
                img_path = Path(image_path)
                if img_path.exists():
                    img = Image.open(img_path)
                    content_parts.append(img)
            except Exception as e:
                # Fallback: text-only if image loading fails
                pass
        
        response = await model_instance.generate_content_async(
            content_parts,
            generation_config=generation_config
        )
        
        return self._parse_json_response(response.text)
    
    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.7
    ) -> str:
        """Chat completion"""
        model_instance = self.genai.GenerativeModel(model or self.default_model)
        
        # Convert messages format
        chat = model_instance.start_chat(history=[])
        for msg in messages[:-1]:  # History
            if msg["role"] == "user":
                chat.send_message(msg["content"])
        
        # Last message
        response = await chat.send_message_async(
            messages[-1]["content"],
            generation_config={"temperature": temperature}
        )
        
        return response.text
    
    async def generate_embedding(
        self,
        text: str,
        model: Optional[str] = None
    ) -> List[float]:
        """Tạo embedding vector"""
        embedding_model = model or "models/embedding-001"
        result = self.genai.embed_content(
            model=embedding_model,
            content=text,
            task_type="retrieval_document"
        )
        return result["embedding"]


class ClaudeClient(BaseAIClient):
    """Client cho Anthropic Claude"""
    
    def __init__(self, api_key: str, default_model: str = "claude-3-opus-20240229"):
        super().__init__(api_key, default_model)
        try:
            from anthropic import AsyncAnthropic
            self.client = AsyncAnthropic(api_key=api_key)
        except ImportError:
            raise ImportError("Cần cài đặt: pip install anthropic")
    
    async def extract_structured_data(
        self,
        prompt: str,
        model: Optional[str] = None,
        temperature: float = 0.2,
        image_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """Trích xuất dữ liệu có cấu trúc"""
        message = await self.client.messages.create(
            model=model or self.default_model,
            max_tokens=4096,
            temperature=temperature,
            messages=[
                {"role": "user", "content": prompt + "\n\nTrả lời CHÍNH XÁC bằng JSON format."}
            ]
        )
        
        content = message.content[0].text
        return self._parse_json_response(content)
    
    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.7
    ) -> str:
        """Chat completion"""
        message = await self.client.messages.create(
            model=model or self.default_model,
            max_tokens=4096,
            temperature=temperature,
            messages=messages
        )
        return message.content[0].text
    
    async def generate_embedding(
        self,
        text: str,
        model: Optional[str] = None
    ) -> List[float]:
        """
        Claude không có embedding API riêng
        Fallback sang OpenAI hoặc raise error
        """
        raise NotImplementedError(
            "Claude không hỗ trợ embedding API. "
            "Vui lòng cấu hình API_EXTRACT_EMBEDDING_NAME sang GPT hoặc GEMINI"
        )


class DeepSeekClient(BaseAIClient):
    """Client cho DeepSeek API (OpenAI-compatible)"""
    
    def __init__(self, api_key: str, default_model: str = "deepseek-chat"):
        super().__init__(api_key, default_model)
        self.base_url = "https://api.deepseek.com/v1"
    
    async def extract_structured_data(
        self,
        prompt: str,
        model: Optional[str] = None,
        temperature: float = 0.2
    ) -> Dict[str, Any]:
        """Trích xuất dữ liệu có cấu trúc"""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "model": model or self.default_model,
                    "messages": [
                        {"role": "system", "content": "Trả lời bằng JSON format."},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": temperature,
                    "response_format": {"type": "json_object"}
                },
                timeout=60.0
            )
            response.raise_for_status()
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            return self._parse_json_response(content)
    
    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.7
    ) -> str:
        """Chat completion"""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "model": model or self.default_model,
                    "messages": messages,
                    "temperature": temperature
                },
                timeout=60.0
            )
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]
    
    async def generate_embedding(
        self,
        text: str,
        model: Optional[str] = None
    ) -> List[float]:
        """Tạo embedding vector (nếu DeepSeek hỗ trợ)"""
        raise NotImplementedError(
            "DeepSeek embedding chưa được implement. "
            "Vui lòng dùng GPT hoặc GEMINI cho embeddings"
        )


class GroqClient(BaseAIClient):
    """Client cho Groq API (OpenAI-compatible)"""
    
    def __init__(self, api_key: str, default_model: str = "llama3-70b-8192"):
        super().__init__(api_key, default_model)
        self.base_url = "https://api.groq.com/openai/v1"
    
    async def extract_structured_data(
        self,
        prompt: str,
        model: Optional[str] = None,
        temperature: float = 0.2,
        image_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """Trích xuất dữ liệu có cấu trúc"""
        # Note: Groq không hỗ trợ vision, bỏ qua image_path
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "model": model or self.default_model,
                    "messages": [
                        {"role": "system", "content": "Trả lời bằng JSON format."},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": temperature
                },
                timeout=60.0
            )
            response.raise_for_status()
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            return self._parse_json_response(content)
    
    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.7
    ) -> str:
        """Chat completion"""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "model": model or self.default_model,
                    "messages": messages,
                    "temperature": temperature
                },
                timeout=60.0
            )
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]
    
    async def generate_embedding(
        self,
        text: str,
        model: Optional[str] = None
    ) -> List[float]:
        """Groq không hỗ trợ embeddings"""
        raise NotImplementedError(
            "Groq không hỗ trợ embedding API. "
            "Vui lòng dùng GPT hoặc GEMINI cho embeddings"
        )


class LocalLLMClient(BaseAIClient):
    """Client cho Local LLM (Ollama format)"""
    
    def __init__(self, api_key: str = "localhost", default_model: str = "llama3"):
        super().__init__(api_key, default_model)
        self.base_url = "http://localhost:11434/v1"
    
    async def extract_structured_data(
        self,
        prompt: str,
        model: Optional[str] = None,
        temperature: float = 0.2,
        image_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """Trích xuất dữ liệu có cấu trúc"""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                json={
                    "model": model or self.default_model,
                    "messages": [
                        {"role": "system", "content": "Trả lời bằng JSON format."},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": temperature,
                    "format": "json"
                },
                timeout=120.0
            )
            response.raise_for_status()
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            return self._parse_json_response(content)
    
    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.7
    ) -> str:
        """Chat completion"""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                json={
                    "model": model or self.default_model,
                    "messages": messages,
                    "temperature": temperature
                },
                timeout=120.0
            )
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]
    
    async def generate_embedding(
        self,
        text: str,
        model: Optional[str] = None
    ) -> List[float]:
        """Tạo embedding với Ollama"""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "http://localhost:11434/api/embeddings",
                json={
                    "model": model or "nomic-embed-text",
                    "prompt": text
                },
                timeout=60.0
            )
            response.raise_for_status()
            data = response.json()
            return data["embedding"]


class AIClientFactory:
    """Factory để tạo AI clients dựa trên configuration"""
    
    @staticmethod
    def get_extraction_client() -> BaseAIClient:
        """
        Lấy client cho extraction task
        
        Returns:
            BaseAIClient instance
            
        Raises:
            ValueError: Nếu API provider không được hỗ trợ
        """
        api_name = settings.API_EXTRACT_NAME
        api_key = settings.get_extraction_api_key()
        model = settings.MODEL_EXTRACT
        
        return AIClientFactory._create_client(api_name, api_key, model)
    
    @staticmethod
    def get_chat_client() -> BaseAIClient:
        """Lấy client cho chat task"""
        api_name = settings.API_CHAT_NAME
        api_key = settings.get_chat_api_key()
        model = settings.MODEL_CHAT
        
        return AIClientFactory._create_client(api_name, api_key, model)
    
    @staticmethod
    def get_embedding_client() -> BaseAIClient:
        """Lấy client cho embedding task"""
        api_name = settings.API_EXTRACT_EMBEDDING_NAME
        api_key = settings.get_embedding_api_key()
        model = settings.MODEL_EXTRACT_EMBEDDING
        
        return AIClientFactory._create_client(api_name, api_key, model)
    
    @staticmethod
    def _create_client(api_name: str, api_key: str, model: str) -> BaseAIClient:
        """
        Tạo AI client instance
        
        Args:
            api_name: Tên API provider
            api_key: API key
            model: Model name
            
        Returns:
            BaseAIClient instance
        """
        client_mapping = {
            "GPT": OpenAIClient,
            "GEMINI": GeminiClient,
            "CLAUDE": ClaudeClient,
            "DEEPSEEK": DeepSeekClient,
            "GROCK": GroqClient,  # Typo trong .env (GROCK vs GROQ)
            "LOCAL": LocalLLMClient,
            "GOOGLE_CLOUD_VERSION": GeminiClient,  # Alias cho Gemini
        }
        
        client_class = client_mapping.get(api_name)
        if not client_class:
            raise ValueError(
                f"API provider '{api_name}' không được hỗ trợ. "
                f"Các options hợp lệ: {list(client_mapping.keys())}"
            )
        
        try:
            return client_class(api_key=api_key, default_model=model)
        except Exception as e:
            raise RuntimeError(
                f"Không thể khởi tạo {api_name} client: {str(e)}"
            )
