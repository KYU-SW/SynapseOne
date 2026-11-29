"""NeuroFocus 모델의 Python 참조 구현.

index.html의 JavaScript와 독립적으로 README의 수식만 보고 작성했다.
테스트(test_model.py)와 HTML 대조(compare_with_html.py)에서 기준으로 사용한다.
"""
import math

K = 8          # 시그모이드 기울기
MID = 0.5      # 시그모이드 중심
CARRY = 0.7    # 수면 부채 이월 비율
SLEEP_TARGET = 8

# 영역별 가중치: s(수면 부채), b(연속 작업), h(작업 시간), c(과제 난이도), r(화면 시간)
WEIGHTS = {
    "prefrontal": {"s": 0.30, "b": 0.20, "h": 0.15, "c": 0.30, "r": 0.05},
    "parietal":   {"s": 0.25, "b": 0.25, "h": 0.10, "c": 0.30, "r": 0.10},
    "temporal":   {"s": 0.35, "b": 0.10, "h": 0.25, "c": 0.20, "r": 0.10},
    "occipital":  {"s": 0.10, "b": 0.10, "h": 0.15, "c": 0.10, "r": 0.55},
}


def sleep_debts(sleeps):
    """요일 순서대로 수면 부채(시간) 리스트를 반환한다."""
    debt, out = 0.0, []
    for sleep in sleeps:
        debt = max(0.0, CARRY * debt + (SLEEP_TARGET - sleep))
        out.append(debt)
    return out


def normalize(day, debt):
    """입력(day: slp, blk, hrs, scr, cog)과 수면 부채를 0~1 값으로 변환한다."""
    return {
        "s": min(1.0, debt / 6),
        "b": min(1.0, day["blk"] / 120),
        "h": min(1.0, day["hrs"] / 10),
        "c": day["cog"] / 10,
        "r": min(1.0, day["scr"] / 10),
    }


def sigmoid_norm(load):
    raw = lambda t: 1 / (1 + math.exp(-K * (t - MID)))
    return (raw(load) - raw(0)) / (raw(1) - raw(0))


def zone_score(weights, x):
    load = sum(weights[k] * x[k] for k in weights)
    return round_half_up(100 * (1 - sigmoid_norm(load)))


def round_half_up(v):
    """JavaScript Math.round와 같은 반올림 (0.5는 올림)."""
    return int(math.floor(v + 0.5))


def status(score):
    if score < 40:
        return "bad"
    if score <= 70:
        return "warn"
    return "ok"


def zone_scores(day, debt):
    x = normalize(day, debt)
    return {z: zone_score(w, x) for z, w in WEIGHTS.items()}


def overall(scores):
    return round_half_up(sum(scores.values()) / len(scores))


def week(days):
    """7일 입력 → (부채 반영 종합 지수, 부채 미반영 종합 지수, 부채) 리스트."""
    debts = sleep_debts([d["slp"] for d in days])
    avg = [overall(zone_scores(d, debt)) for d, debt in zip(days, debts)]
    base = [overall(zone_scores(d, 0)) for d in days]
    return avg, base, debts
