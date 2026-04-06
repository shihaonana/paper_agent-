import json
import logging
import re
from typing import Any, Dict, Optional

from openai import AuthenticationError, BadRequestError, OpenAI

from app.config import get_settings

logger = logging.getLogger(__name__)


class LLMService:
    """Unified LLM service using an OpenAI-compatible API."""

    def __init__(self) -> None:
        settings = get_settings()
        self.model_name = settings.model_name
        self.api_key = (settings.openai_api_key or "").strip()
        self.base_url = settings.openai_base_url

        self.client = OpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
        )

    def _validate_config(self) -> None:
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY 为空，请在 .env 中填写真实可用的 key。")

        placeholder_markers = [
            "your_real_api_key",
            "your_api_key_here",
            "sk-xxxx",
        ]
        lowered = self.api_key.lower()
        if any(marker in lowered for marker in placeholder_markers):
            raise ValueError("当前 OPENAI_API_KEY 仍是占位值，请替换成真实可用 key。")

    def generate_json(self, system_prompt: str, user_prompt: str) -> Dict[str, Any]:
        self._validate_config()
        logger.info("Calling LLM model=%s", self.model_name)

        full_system_prompt = (
            system_prompt
            + "\n\n"
            + "You must output JSON only. "
              "Do not include explanations, markdown, or code fences. "
              "Keep every string concise. "
              "If you cannot determine a field, use null or []."
        )

        content: Optional[str] = None

        try:
            content = self._chat(full_system_prompt, user_prompt, temperature=0.2)
            return self._parse_json_from_text(content)
        except ValueError:
            logger.warning("Primary JSON parse failed. Trying compact repair prompt.")
            if content:
                repaired = self._repair_json_via_llm(content)
                try:
                    return self._parse_json_from_text(repaired)
                except ValueError:
                    logger.warning("Repair JSON parse failed. Trying compact re-generation.")

            compact_user_prompt = self._build_compact_retry_prompt(user_prompt)
            compact_content = self._chat(full_system_prompt, compact_user_prompt, temperature=0.0)
            return self._parse_json_from_text(compact_content)

    def generate_text(self, system_prompt: str, user_prompt: str) -> str:
        logger.info("Calling LLM text model=%s", self.model_name)
        try:
            self._validate_config()
            return self._chat(system_prompt, user_prompt, temperature=0.3).strip()
        except ValueError as exc:
            logger.warning("LLM text generation skipped or failed: %s", exc)
            return (
                f"无法生成回答：{exc}\n\n"
                "请在项目根目录的 `.env` 中配置可用的 OPENAI_API_KEY"
                "（及与之匹配的 OPENAI_BASE_URL、MODEL_NAME）。"
            )

    def _chat(self, system_prompt: str, user_prompt: str, temperature: float) -> str:
        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                temperature=temperature,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            )
        except AuthenticationError as exc:
            raise ValueError("LLM 鉴权失败。请检查 OPENAI_API_KEY / OPENAI_BASE_URL / MODEL_NAME 是否匹配。") from exc
        except BadRequestError as exc:
            raise ValueError("LLM 请求参数不被当前兼容接口支持，请检查 base_url、model_name 或请求参数。") from exc

        content = response.choices[0].message.content
        if not content:
            raise ValueError("LLM 返回为空。")
        return content.strip()

    def _repair_json_via_llm(self, broken_text: str) -> str:
        logger.warning("Trying LLM-based JSON repair.")

        repair_system_prompt = (
            "You repair malformed JSON. "
            "Return one valid JSON object only. "
            "Do not add markdown, explanation, or code fences. "
            "Keep strings concise."
        )
        repair_user_prompt = f"""
The following content is intended to be JSON but may be truncated or malformed.
Please repair it into one valid JSON object while preserving meaning as much as possible.

Malformed content:
{broken_text}
""".strip()

        repaired = self._chat(repair_system_prompt, repair_user_prompt, temperature=0.0)
        if not repaired:
            raise ValueError("LLM JSON 修复失败，返回为空。")
        return repaired

    def _build_compact_retry_prompt(self, original_user_prompt: str) -> str:
        return (
            original_user_prompt
            + "\n\n"
            + "Retry with much shorter strings. "
              "Each field must be concise. "
              "ai_comment must be under 12 words. "
              "results must be under 18 words. "
              "innovation_points / experiment_methods / datasets each contain at most 3 items."
        )

    def _parse_json_from_text(self, text: str) -> Dict[str, Any]:
        text = text.strip()

        # 1) direct parse
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass

        # 2) fenced json
        fenced_match = re.search(r"```json\s*(\{.*?\})\s*```", text, re.DOTALL | re.IGNORECASE)
        if fenced_match:
            json_text = fenced_match.group(1)
            try:
                return json.loads(json_text)
            except json.JSONDecodeError:
                pass

        # 3) first {...} block
        brace_match = re.search(r"(\{.*)", text, re.DOTALL)
        if brace_match:
            candidate = brace_match.group(1).strip()
            cleaned = self._best_effort_cleanup(candidate)
            try:
                return json.loads(cleaned)
            except json.JSONDecodeError:
                pass

        # 4) full cleanup
        cleaned_full = self._best_effort_cleanup(text)
        try:
            return json.loads(cleaned_full)
        except json.JSONDecodeError:
            logger.error("Failed to parse JSON from LLM response: %s", text)
            raise ValueError("LLM 返回内容不是合法 JSON。")

    def _best_effort_cleanup(self, text: str) -> str:
        cleaned = text.strip()

        # remove markdown fences
        cleaned = re.sub(r"^```json", "", cleaned, flags=re.IGNORECASE).strip()
        cleaned = re.sub(r"^```", "", cleaned).strip()
        cleaned = re.sub(r"```$", "", cleaned).strip()

        # keep from first { onward
        first_brace = cleaned.find("{")
        if first_brace != -1:
            cleaned = cleaned[first_brace:]

        # remove obvious trailing commentary after the JSON body
        trailing_markers = [
            "\nPrimary JSON parse failed",
            "\nTrying LLM-based JSON repair",
            "\nINFO:",
            "\nWARNING:",
            "\nERROR:",
        ]
        for marker in trailing_markers:
            idx = cleaned.find(marker)
            if idx != -1:
                cleaned = cleaned[:idx].strip()

        # try to close unclosed quote at end
        quote_count = cleaned.count('"') - cleaned.count('\\"')
        if quote_count % 2 == 1:
            cleaned += '"'

        # balance braces
        open_braces = cleaned.count("{")
        close_braces = cleaned.count("}")
        if close_braces < open_braces:
            cleaned += "}" * (open_braces - close_braces)

        # balance brackets
        open_brackets = cleaned.count("[")
        close_brackets = cleaned.count("]")
        if close_brackets < open_brackets:
            cleaned += "]" * (open_brackets - close_brackets)

        # remove trailing commas before ] or }
        cleaned = re.sub(r",\s*([}\]])", r"\1", cleaned)

        return cleaned