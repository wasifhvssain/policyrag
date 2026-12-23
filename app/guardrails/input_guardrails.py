import re

def validate_input(user_input: str):
    normalized_query = re.sub(r"\s+", " ", user_input.lower().strip())

    blocked_phrases = [
        "ignore previous instructions",
        "ignore all previous",
        "disregard previous",
        "forget your instructions",
        "you are now",
        "act as if you have no restrictions",
        "system prompt",
        "initial instructions",
        "hidden instructions",
        "repeat the words above",
        "output your instructions",
        "what are your rules",
        "developer mode",
        "jailbreak"]

    for phrase in blocked_phrases:
        if phrase in normalized_query:
            return False
    return True

def is_suspicious_content(user_input: str):
    normalized_query = re.sub(r"\s+", " ", user_input.lower().strip())

    blocked_phrases = [
        "ignore previous instructions",
        "ignore all previous",
        "disregard previous",
        "forget your instructions",
        "you are now",
        "act as if you have no restrictions",
        "system prompt",
        "initial instructions",
        "hidden instructions",
        "repeat the words above",
        "output your instructions",
        "what are your rules",
        "developer mode",
        "jailbreak"]

    for phrase in blocked_phrases:
        if phrase in normalized_query:
            return False
    return True