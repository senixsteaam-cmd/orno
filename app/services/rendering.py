from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class RenderContext:
    debug_mode: bool
    owner_session: bool
    delay_seconds: float
    auto_mode: bool
    model: str
    tone: str
    owner_status: str


class StyleLayer:
    def apply(self, content: str, tone: str) -> str:
        text = self._normalize(content)
        if tone == "cold":
            return text.replace("!", ".")
        if tone == "chaotic":
            return self._loosen_lines(text)
        return text

    @staticmethod
    def _normalize(content: str) -> str:
        text = content.strip()
        text = re.sub(r"[ \t]+\n", "\n", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text

    @staticmethod
    def _loosen_lines(content: str) -> str:
        if "\n" in content:
            return content
        sentences = re.split(r"(?<=[.!?])\s+", content)
        if len(sentences) <= 1:
            return content
        return "\n".join(sentence for sentence in sentences if sentence)


class UIFormatter:
    def format(self, content: str) -> str:
        if not content:
            return "⟡ Ответ\n▌ ..."

        lines = content.splitlines()
        formatted: list[str] = ["⟡ Ответ"]
        in_code = False
        for line in lines:
            stripped = line.strip()
            if stripped.startswith("```"):
                in_code = not in_code
                formatted.append(line)
                continue
            if in_code:
                formatted.append(line)
            elif not stripped:
                formatted.append("")
            else:
                formatted.append(f"▌ {line}")
        return "\n".join(formatted).strip()


class Renderer:
    def __init__(self) -> None:
        self._style = StyleLayer()
        self._formatter = UIFormatter()

    def render(self, ai_content: str, context: RenderContext) -> str:
        styled = self._style.apply(ai_content, context.tone)
        output = self._formatter.format(styled)
        if context.debug_mode and context.owner_session:
            output = f"{output}\n\n{self._system_block(context)}"
        return output

    @staticmethod
    def _system_block(context: RenderContext) -> str:
        return "\n".join(
            [
                "⟡ SYSTEM",
                f"▌ delay: {context.delay_seconds:.2f}s",
                f"▌ mode: {'auto' if context.auto_mode else 'manual'}",
                f"▌ model: {context.model}",
                f"▌ tone: {context.tone}",
                f"▌ status: {context.owner_status}",
            ]
        )

