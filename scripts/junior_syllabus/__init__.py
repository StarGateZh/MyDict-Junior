"""Junior High English curriculum modules."""


def w(
    word: str,
    pos: str,
    old_meaning: str,
    new_meaning: str,
    mnemonic: str,
    example: str,
    tags: str,
) -> dict[str, str]:
    return {
        "word": word,
        "pos": pos,
        "old_meaning": old_meaning,
        "new_meaning": new_meaning,
        "mnemonic": mnemonic,
        "example": example,
        "tags": tags,
    }
