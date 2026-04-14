import json
import logging
from pathlib import Path

from app.config import get_config
from app.models import GeneratedCopy, VideoTask

logger = logging.getLogger(__name__)

try:
    from openai import OpenAI
except ImportError:  # pragma: no cover
    OpenAI = None


def _safe_json_loads(text: str) -> object:
    return json.loads(text.strip())


class LLMService:
    def __init__(self) -> None:
        self.config = get_config()
        self.prompt_dir = self.config.base_dir / "app" / "templates" / "prompts"

    def _read_prompt(self, name: str) -> str:
        return (self.prompt_dir / name).read_text(encoding="utf-8")

    def _build_context(self, task: VideoTask) -> dict[str, str | int]:
        return {
            "book_name": task.book_name,
            "author": task.author,
            "quote": task.quote,
            "style": task.style,
            "audience": task.audience or "泛读书用户",
            "title_mode": task.title_mode,
            "duration": task.duration,
        }

    # -------------------- Mock --------------------
    def _mock_titles(self, task: VideoTask) -> list[str]:
        return [
            f"《{task.book_name}》最扎心的一句话",
            f"这句书摘说透了{task.style}",
            f"真正困住你的也许不是别人",
            f"越早明白这句话越不内耗",
            f"看完这句你会重新理解自己",
        ]

    def _mock_cover_texts(self, task: VideoTask) -> list[str]:
        return [
            "别再讨好所有人",
            "你可以不被喜欢",
            "停止精神内耗",
        ]

    def _mock_script(self, task: VideoTask) -> str:
        return (
            f"很多人活得很累，不是事情太多，而是太在意别人怎么看。"
            f"《{task.book_name}》里有一句话特别扎心：{task.quote}。"
            f"当你开始按自己的意愿生活，就一定会有人不理解你。"
            f"但那不代表你错了，反而说明你终于开始为自己而活。"
            f"如果你也总在内耗，这本书真的值得读一遍。"
        )

    def _mock_publish(self, task: VideoTask, script: str) -> dict[str, list[str] | str]:
        return {
            "publish_copy": (
                f"有些人活得累，不是因为事情多，而是太在意别人的评价。"
                f"《{task.book_name}》这句话真的很值得反复看：{task.quote}。"
                "如果你也总在精神内耗，建议读读原书，已经放在橱窗。"
            ),
            "hashtags": [
                f"#{task.book_name}",
                "#读书",
                "#好书推荐",
                "#成长",
                "#心理学",
            ],
        }

    # -------------------- Ark (Doubao) --------------------
    def _ark_client(self):
        if OpenAI is None:
            raise RuntimeError("openai package not installed. Please pip install -r requirements.txt")

        api_base = getattr(self.config, "ark_api_base", "") or ""
        api_key = getattr(self.config, "ark_api_key", "") or ""
        if not api_base or not api_key:
            raise RuntimeError("ARK_API_BASE/ARK_API_KEY not configured in .env")

        return OpenAI(base_url=api_base, api_key=api_key)

    def _ark_chat(self, prompt: str) -> str:
        model = getattr(self.config, "ark_model", "") or ""
        if not model:
            raise RuntimeError("ARK_MODEL not configured in .env")

        client = self._ark_client()
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": "你是一个短视频书摘文案专家。严格按用户要求输出，不要多说解释。"},
                {"role": "user", "content": prompt},
            ],
            temperature=0.8,
        )
        return resp.choices[0].message.content or ""

    def _ark_json(self, prompt: str) -> object:
        # Strict JSON strategy (A): if not valid JSON, retry once with stronger instruction.
        text = self._ark_chat(prompt)
        try:
            return _safe_json_loads(text)
        except Exception:
            retry_prompt = prompt + "\n\n再次强调：只能输出严格 JSON（不要 markdown，不要解释，不要多余文字）。"
            text2 = self._ark_chat(retry_prompt)
            return _safe_json_loads(text2)

    def _ark_text(self, prompt: str) -> str:
        text = self._ark_chat(prompt)
        return text.strip()

    def _ark_generate(self, task: VideoTask) -> GeneratedCopy:
        ctx = self._build_context(task)

        title_prompt = self._read_prompt("title_prompt.txt").format(**ctx)
        cover_prompt = self._read_prompt("cover_prompt.txt").format(**ctx)
        script_prompt = self._read_prompt("script_prompt.txt").format(**ctx)

        titles_obj = self._ark_json(title_prompt)
        cover_obj = self._ark_json(cover_prompt)
        script_text = self._ark_text(script_prompt)

        titles = list(titles_obj) if isinstance(titles_obj, list) else []
        cover_texts = list(cover_obj) if isinstance(cover_obj, list) else []

        publish_prompt = self._read_prompt("publish_prompt.txt").format(
            **{**ctx, "script": script_text}
        )
        publish_obj = self._ark_json(publish_prompt)

        publish_copy = ""
        hashtags: list[str] = []
        if isinstance(publish_obj, dict):
            publish_copy = str(publish_obj.get("publish_copy", "")).strip()
            raw_tags = publish_obj.get("hashtags", [])
            if isinstance(raw_tags, list):
                hashtags = [str(x).strip() for x in raw_tags if str(x).strip()]

        if not titles:
            titles = self._mock_titles(task)
        if not cover_texts:
            cover_texts = self._mock_cover_texts(task)
        if not publish_copy:
            publish_copy = self._mock_publish(task, script_text)["publish_copy"]  # type: ignore[index]

        return GeneratedCopy(
            titles=titles[:5],
            cover_texts=cover_texts[:3],
            script=script_text,
            publish_copy=publish_copy,
            hashtags=hashtags[:5] or list(self._mock_publish(task, script_text)["hashtags"]),  # type: ignore[index]
        )

    # -------------------- Public --------------------
    def generate_copy(self, task: VideoTask) -> GeneratedCopy:
        provider = (self.config.model_provider or "mock").lower()
        if provider in {"ark", "doubao", "volcengine"}:
            return self._ark_generate(task)

        if provider != "mock":
            logger.warning("MODEL_PROVIDER=%s not implemented; falling back to mock output.", provider)

        titles = self._mock_titles(task)
        cover_texts = self._mock_cover_texts(task)
        script = self._mock_script(task)
        publish_data = self._mock_publish(task, script)

        return GeneratedCopy(
            titles=titles,
            cover_texts=cover_texts,
            script=script,
            publish_copy=str(publish_data["publish_copy"]),
            hashtags=list(publish_data["hashtags"]),
        )


def generate_copy(task: VideoTask) -> GeneratedCopy:
    return LLMService().generate_copy(task)
