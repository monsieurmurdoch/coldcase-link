"""Pure comparison of dated records. No identifier, name, label or network input."""
from dataclasses import dataclass
from datetime import date
from math import asin, cos, log1p, radians, sin, sqrt


@dataclass(frozen=True)
class Facts:
    day: date
    latitude: float
    longitude: float
    sex: str = ""
    low: float = 0
    high: float = 120

    def __post_init__(self):
        if not (-90 <= self.latitude <= 90 and -180 <= self.longitude <= 180):
            raise ValueError("invalid coordinates")
        if not 0 <= self.low <= self.high <= 120:
            raise ValueError("invalid age range")
        if self.sex not in ("M", "F", ""):
            raise ValueError("use M, F, or unknown")


@dataclass(frozen=True)
class Comparison:
    points: float
    km: float
    days: int
    age_gap: float
    sex: str
    ages_known: bool

    @property
    def baseline(self):
        return round(100 - 12 * log1p(self.km / 25) - 9 * log1p(self.days / 30), 6)


def distance(a, b):
    lat1, lat2 = radians(a.latitude), radians(b.latitude)
    arc = (sin((lat2 - lat1) / 2) ** 2 +
           cos(lat1) * cos(lat2) * sin(radians(b.longitude - a.longitude) / 2) ** 2)
    return 12742 * asin(sqrt(min(1, arc)))


def compare(missing: Facts, found: Facts):
    days = (found.day - missing.day).days
    if days < 0:
        return None
    # Death could be any time from disappearance to discovery.
    upper = missing.high + days / 365.2425
    gap = max(0, missing.low - found.high, found.low - upper)
    known = all((x.low, x.high) != (0, 120) for x in (missing, found))
    sex = "unknown" if not (missing.sex and found.sex) else (
        "consistent" if missing.sex == found.sex else "conflict")
    km = distance(missing, found)
    cost = 12 * log1p(km / 25) + 9 * log1p(days / 30)
    cost += min(40, 4 * gap) if known else 6
    cost += {"conflict": 42, "consistent": 0, "unknown": 6}[sex]
    return Comparison(round(100 - cost, 6), km, days, gap, sex, known)


def flag(best, next_points):
    """A conservative review flag, never a probability or identification."""
    return (best.points >= 70 and best.points - next_points >= 8
            and best.ages_known and best.age_gap == 0 and best.sex == "consistent")
