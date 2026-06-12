"""Incrementally extract the answer field from a streaming JSON object."""


def extract_answer_text(buffer: str) -> str:
    key = '"answer"'
    idx = buffer.find(key)
    if idx < 0:
        return ""

    rest = buffer[idx + len(key) :].lstrip()
    if not rest.startswith(":"):
        return ""
    rest = rest[1:].lstrip()
    if not rest.startswith('"'):
        return ""

    chars: list[str] = []
    i = 1
    while i < len(rest):
        ch = rest[i]
        if ch == '"':
            break
        if ch == "\\" and i + 1 < len(rest):
            nxt = rest[i + 1]
            escapes = {
                "n": "\n",
                "r": "\r",
                "t": "\t",
                '"': '"',
                "\\": "\\",
            }
            if nxt in escapes:
                chars.append(escapes[nxt])
                i += 2
                continue
        chars.append(ch)
        i += 1
    return "".join(chars)
