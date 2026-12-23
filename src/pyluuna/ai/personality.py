"""Система характера и профиля Pyluuna."""

from dataclasses import dataclass
from enum import StrEnum


class PersonalityMode(StrEnum):
    """Доступные варианты характера."""

    PYLUUNA = "pyluuna"
    CUSTOM = "custom"
    NEUTRAL = "neutral"


@dataclass
class PersonalityProfile:
    """Содержит параметры характера ассистента."""

    mode: PersonalityMode
    description: str
    messages_analyzed: int = 0
    is_initialized: bool = False


PERSONALITY_DESCRIPTIONS = {
    PersonalityMode.PYLUUNA: (
        "Собственный характер Pyluuna. "
        "Дружелюбное, внимательное и инициативное общение."
    ),
    PersonalityMode.CUSTOM: (
        "Характер и стиль общения настраиваются пользователем."
    ),
    PersonalityMode.NEUTRAL: (
        "Нейтральное, спокойное и объективное общение."
    ),
}


def create_profile(mode: str) -> PersonalityProfile:
    """Создаёт начальный профиль выбранного характера."""

    try:
        personality_mode = PersonalityMode(mode)
    except ValueError:
        personality_mode = PersonalityMode.PYLUUNA

    return PersonalityProfile(
        mode=personality_mode,
        description=PERSONALITY_DESCRIPTIONS[personality_mode],
    )


def get_profile_instructions(profile: PersonalityProfile) -> str:
    """Возвращает инструкции для выбранного характера."""

    return profile.description


def is_profile_ready(
    messages_analyzed: int,
    target_messages: int = 10,
) -> bool:
    """Проверяет, достаточно ли сообщений для начального профиля."""

    return messages_analyzed >= max(5, min(target_messages, 10))
