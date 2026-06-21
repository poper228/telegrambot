"""Parse sticker number input like '1-5, 10, 15-20, 33' into a sorted list of ints."""
from config import MIN_STICKER, MAX_STICKER


def parse_sticker_input(text: str) -> tuple[list[int], list[str]]:
    """
    Returns (valid_numbers, errors).
    Supports: single numbers, ranges (1-5), comma/space/newline separated.
    """
    numbers: set[int] = set()
    errors: list[str] = []

    # normalize separators
    text = text.replace("\n", ",").replace(";", ",")
    parts = [p.strip() for p in text.split(",") if p.strip()]

    for part in parts:
        if "-" in part:
            # could be a range
            halves = part.split("-", 1)
            if len(halves) == 2 and halves[0].isdigit() and halves[1].isdigit():
                start, end = int(halves[0]), int(halves[1])
                if start > end:
                    errors.append(f"Неверный диапазон: {part}")
                    continue
                for n in range(start, end + 1):
                    if MIN_STICKER <= n <= MAX_STICKER:
                        numbers.add(n)
                    else:
                        errors.append(f"{n} вне диапазона ({MIN_STICKER}–{MAX_STICKER})")
            else:
                errors.append(f"Не могу распознать: '{part}'")
        elif part.isdigit():
            n = int(part)
            if MIN_STICKER <= n <= MAX_STICKER:
                numbers.add(n)
            else:
                errors.append(f"{n} вне диапазона ({MIN_STICKER}–{MAX_STICKER})")
        else:
            errors.append(f"Не могу распознать: '{part}'")

    return sorted(numbers), errors


def format_sticker_list(numbers: list[int]) -> str:
    """Compress [1,2,3,5,6,10] → '1-3, 5-6, 10'."""
    if not numbers:
        return "пусто"
    nums = sorted(numbers)
    ranges = []
    start = end = nums[0]
    for n in nums[1:]:
        if n == end + 1:
            end = n
        else:
            ranges.append((start, end))
            start = end = n
    ranges.append((start, end))
    parts = []
    for s, e in ranges:
        parts.append(str(s) if s == e else f"{s}-{e}")
    return ", ".join(parts)
