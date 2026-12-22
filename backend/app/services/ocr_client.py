import base64
from dataclasses import dataclass
import httpx

from app.config import settings


@dataclass
class OcrResult:
    ok: bool
    engine_name: str
    status: str  # success | fallback | failed
    raw_text: str
    error_message: str = ""


def recognize_image_words(image_bytes: bytes, content_type: str) -> OcrResult:
    """
    通过后端环境变量配置的可插拔 OpenAI 兼容视觉模型/OCR 接口识别图片文字。
    - 未配置 OCR_API_KEY / OCR_API_BASE 时优雅降级为本地对照转录，绝不 500 崩溃。
    - API 密钥仅留在服务端环境变量，绝不暴露给前端。
    """
    api_base = settings.ocr_api_base.strip().rstrip("/")
    api_key = settings.ocr_api_key.strip()
    model = settings.ocr_model.strip() or "glm-4v-flash"

    if not api_base or not api_key:
        return OcrResult(
            ok=False,
            engine_name="local-preview-only",
            status="fallback",
            raw_text="",
            error_message="服务端尚未配置 OCR_API_KEY，已保留压缩图片预览，可对照图片输入转录文本或体验模拟手写纸条。",
        )

    mime = content_type if content_type.startswith("image/") else "image/jpeg"
    b64 = base64.b64encode(image_bytes).decode("ascii")
    endpoint = api_base if api_base.endswith("/chat/completions") else f"{api_base}/chat/completions"

    payload = {
        "model": model,
        "temperature": 0.1,
        "messages": [
            {
                "role": "system",
                "content": (
                    "你是一个英语生词纸条转录助手。请只逐行输出图片中出现的英文单词及其同行中文注释或页码，"
                    "每行一条，不要添加任何解释、序号总结或 Markdown 代码块。"
                ),
            },
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": "请转录这张照片里的英文生词和同行备注："},
                    {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}},
                ],
            },
        ],
    }

    try:
        with httpx.Client(timeout=settings.ocr_timeout_sec) as client:
            resp = client.post(
                endpoint,
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json=payload,
            )
            resp.raise_for_status()
            data = resp.json()
            text = (
                data.get("choices", [{}])[0]
                .get("message", {})
                .get("content", "")
                .strip()
            )
            return OcrResult(
                ok=True,
                engine_name=f"vision:{model}",
                status="success" if text else "empty",
                raw_text=text,
            )
    except Exception as exc:
        return OcrResult(
            ok=False,
            engine_name=f"vision:{model}",
            status="failed",
            raw_text="",
            error_message=f"云端 OCR 调用超时或失败（已降级为对照转录）：{type(exc).__name__}",
        )
