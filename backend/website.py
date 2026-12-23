"""Infer a history label from explicit clues in policy text."""
import re

TITLE = re.compile(
    r"^(?:(?P<prefix>.+?)(?:['’]s)?\s+(?:website\s+)?privacy (?:policy|notice)"
    r"|privacy (?:policy|notice)\s*[-–—:|]\s*(?P<suffix>.+))$",
    re.I,
)
CONTACT = re.compile(r"\b(?:privacy|dpo)@([a-z0-9][a-z0-9.-]*\.[a-z]{2,})\b", re.I)


def infer_website_name(text):
    for line in text.splitlines()[:8]:
        line = line.strip()
        if len(line) > 100:
            continue
        match = TITLE.fullmatch(line)
        if match:
            name = (match["prefix"] or match["suffix"]).strip(" -–—:|")
            if name.casefold() not in {"our", "this", "your", "the"} and name:
                return name
    domains = {host.lower() for host in CONTACT.findall(text)}
    if len(domains) == 1:
        return domains.pop()
    return None
