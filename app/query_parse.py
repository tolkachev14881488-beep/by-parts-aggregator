"""Parse free-text queries like «опель астра g 2012 клапанная крышка»."""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.models import SearchRequest

# Canonical brand -> aliases (lowercase, without punctuation)
_BRANDS: dict[str, list[str]] = {
    "Opel": ["опель", "opel"],
    "Volkswagen": ["volkswagen", "vw", "фольксваген", "фольцваген"],
    "Audi": ["audi", "ауди"],
    "BMW": ["bmw", "бмв"],
    "Mercedes-Benz": ["mercedes", "mercedes-benz", "мерседес", "мерс"],
    "Ford": ["ford", "форд"],
    "Renault": ["renault", "рено"],
    "Peugeot": ["peugeot", "пежо"],
    "Citroen": ["citroen", "citroën", "ситроен"],
    "Toyota": ["toyota", "тойота"],
    "Nissan": ["nissan", "ниссан"],
    "Honda": ["honda", "хонда"],
    "Mazda": ["mazda", "мазда"],
    "Hyundai": ["hyundai", "хендай", "хёндай"],
    "Kia": ["kia", "киа"],
    "Skoda": ["skoda", "шкода"],
    "Seat": ["seat", "сеат"],
    "Chevrolet": ["chevrolet", "шевроле", "chevy"],
    "Lada": ["lada", "ваз", "vaz", "лада", "автоваз"],
    "Daewoo": ["daewoo", "дэу", "деу"],
    "Mitsubishi": ["mitsubishi", "митсубиси", "митсубиши"],
    "Subaru": ["subaru", "субару"],
    "Volvo": ["volvo", "вольво"],
    "Fiat": ["fiat", "фиат"],
    "Jeep": ["jeep", "джип"],
    "Land Rover": ["land rover", "ленд ровер", "landrover"],
    "Infiniti": ["infiniti", "инфинити"],
    "Lexus": ["lexus", "лексус"],
    "Suzuki": ["suzuki", "сузуки"],
    "Dacia": ["dacia", "дачия", "дача"],
    "Geely": ["geely", "джили", "гели"],
    "Chery": ["chery", "чери"],
    "Haval": ["haval", "хавал"],
}

_BRAND_BY_ALIAS: dict[str, str] = {}
for canonical, aliases in _BRANDS.items():
    for alias in aliases:
        _BRAND_BY_ALIAS[alias] = canonical
    _BRAND_BY_ALIAS[canonical.lower()] = canonical

# Cyrillic + Latin part-related words (start of part_name segment)
_PART_HINTS = frozenset(
    """
    клапанная крышка крышка колодки тормозные фильтр масляный воздушный
    салонный амортизатор пружина ремень цепь ГРМ помпа радиатор термостат
    свеча катушка зажигания датчик насос ступица подшипник шаровая рычаг
    сайлентблок втулка стойка стабилизатор тяга наконечник суппорт диск
    барабан колодка прокладка сальник хомут патрубок бак бензонасос
    форсунка турбина клапан поршень вкладыш шатун маслосъемный распредвал
    коленвал маховик сцепление корзина выжимной подшипник привод шрус
    пыльник амортизаторная опора крепление глушитель катализатор лямбда
    зеркало фара лампа стекло дворник моторчик замок ручка бампер капот
    крыло дверь порог коврик ремень генератор стартер аккумулятор
    антифриз масло жидкость омыватель тормозная жидкость
    valve cover brake pad oil filter shock absorber timing belt water pump
    thermostat spark plug coil sensor pump hub bearing ball joint arm bush
    stabilizer tie rod end caliper rotor gasket seal hose tank fuel pump
    injector turbo clutch flywheel driveshaft cv boot mirror headlight
    """.split()
)

_MODEL_TOKENS = frozenset(
    "g h j f i ii iii iv v vi vii viii ix x xi xii "
    "gt gti tdi cdi dci hdi tdci cdti ecotec "
    "джи дж эйч аш икс "
    "sedan седан hatch хетчбек wagon универсал "
    "coupe купе cabrio кабриолет cross country tour sport".split()
)

_RU_MODEL_LETTER = {"джи": "G", "дж": "G", "эйч": "H", "аш": "H", "икс": "X", "джит": "GT"}

# Cyrillic model names -> Latin for site search
_MODEL_LATIN: dict[str, str] = {
    "астра": "Astra",
    "поло": "Polo",
    "гольф": "Golf",
    "пассат": "Passat",
    "веста": "Vesta",
    "гранта": "Granta",
    "калина": "Kalina",
    "логан": "Logan",
    "дастер": "Duster",
    "сандеро": "Sandero",
    "фокус": "Focus",
    "мондео": "Mondeo",
    "корса": "Corsa",
    "инсигния": "Insignia",
    "мокка": "Mokka",
    "круз": "Cruze",
    "ланос": "Lanos",
    "акцент": "Accent",
    "солярис": "Solaris",
    "рио": "Rio",
    "сид": "Ceed",
    "тиго": "Tiggo",
}

_YEAR_RE = re.compile(r"\b(19[5-9]\d|20[0-3]\d)\b")


@dataclass
class ParsedQuery:
    brand: str
    model: str
    year: int | None
    part_name: str
    raw_query: str
    brand_ru: str | None = None

    def search_text(self) -> str:
        """Full text for site search boxes (Latin brand + model when possible)."""
        model = self.model
        low = model.lower()
        for ru, en in _MODEL_LATIN.items():
            if ru in low:
                model = re.sub(re.escape(ru), en, model, flags=re.IGNORECASE)
        parts = [self.brand, model]
        if self.year:
            parts.append(str(self.year))
        parts.append(self.part_name)
        return " ".join(p for p in parts if p and p != "—").strip()

    def to_request(self, city: str | None = None) -> SearchRequest:
        return SearchRequest(
            brand=self.brand,
            model=self.model,
            year=self.year,
            part_name=self.part_name,
            city=city,
        )


def _normalize(text: str) -> str:
    text = text.lower().strip()
    text = text.replace("ё", "е")
    text = re.sub(r"[^\w\s\-+]", " ", text, flags=re.UNICODE)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def _find_brand(text: str) -> tuple[str, str, int] | None:
    """Return (canonical_brand, matched_span, end_index in text)."""
    norm = _normalize(text)
    best: tuple[str, str, int] | None = None
    for alias, canonical in _BRAND_BY_ALIAS.items():
        if alias not in norm:
            continue
        idx = norm.find(alias)
        if best is None or idx < best[2] or (idx == best[2] and len(alias) > len(best[1])):
            best = (canonical, alias, idx)
    if not best:
        return None
    canonical, alias, idx = best
    end = idx + len(alias)
    return canonical, alias, end


def _tokenize(text: str) -> list[str]:
    return [t for t in _normalize(text).split() if t]


def _is_part_token(token: str) -> bool:
    if token in _PART_HINTS:
        return True
    # only match clear part-word prefixes (avoid matching short model names)
    if len(token) < 5:
        return False
    return any(token.startswith(h[:5]) for h in _PART_HINTS if len(h) >= 5)


def _looks_like_model_token(token: str) -> bool:
    if token in _MODEL_TOKENS:
        return True
    if len(token) <= 2 and token.isalnum():
        return True
    if re.fullmatch(r"[a-z]\d{1,2}", token):
        return True
    if re.fullmatch(r"\d{1,2}[a-z]?", token):
        return True
    return False


def parse_natural_query(query: str, city: str | None = None) -> ParsedQuery:
    raw = query.strip()
    if not raw:
        raise ValueError("Пустой запрос")

    year: int | None = None
    year_match = _YEAR_RE.search(raw)
    if year_match:
        year = int(year_match.group(1))

    brand_match = _find_brand(raw)
    if not brand_match:
        raise ValueError(
            "Не удалось определить марку. Укажите, например: Опель, Volkswagen, Renault…"
        )

    brand, alias, brand_end = brand_match
    brand_ru = alias if re.search(r"[а-я]", alias) else None

    tokens = _tokenize(raw)
    # drop brand tokens from start
    alias_tokens = _normalize(alias).split()
    while tokens and tokens[0] in alias_tokens:
        tokens.pop(0)
        if len(alias_tokens) > 1:
            alias_tokens.pop(0)

    if year_match:
        tokens = [t for t in tokens if t != str(year)]

    model_tokens: list[str] = []
    part_tokens: list[str] = []
    phase = "model"

    for i, tok in enumerate(tokens):
        if phase == "model":
            if _is_part_token(tok):
                phase = "part"
                part_tokens.append(tok)
                continue
            # next word starts the part name (e.g. «клапанная крышка»), keep model suffixes like G / джи
            if i + 1 < len(tokens) and _is_part_token(tokens[i + 1]):
                if _looks_like_model_token(tok) or not model_tokens:
                    model_tokens.append(tok)
                else:
                    phase = "part"
                    part_tokens.append(tok)
                continue
            if model_tokens and not _looks_like_model_token(tok):
                if any(_is_part_token(t) for t in tokens[i:]):
                    phase = "part"
                    part_tokens.append(tok)
                    continue
            model_tokens.append(tok)
        else:
            part_tokens.append(tok)

    model = " ".join(model_tokens).strip()
    part_name = " ".join(part_tokens).strip()

    if not part_name:
        # fallback: everything after model in original string
        if model_tokens:
            part_name = " ".join(tokens[len(model_tokens) :]).strip()
        if not part_name:
            raise ValueError("Не удалось определить название детали")

    if not model:
        model = "—"

    # Title-case model for search (astra g -> Astra G)
    model_words: list[str] = []
    for w in model.split():
        if w in _RU_MODEL_LETTER:
            model_words.append(_RU_MODEL_LETTER[w])
        elif len(w) <= 2 and w.isalpha():
            model_words.append(w.upper())
        else:
            model_words.append(w.capitalize())
    model_display = " ".join(model_words)

    return ParsedQuery(
        brand=brand,
        model=model_display,
        year=year,
        part_name=part_name,
        raw_query=raw,
        brand_ru=brand_ru,
    )


def parse_search_input(
    *,
    query: str | None = None,
    brand: str | None = None,
    model: str | None = None,
    year: int | None = None,
    part_name: str | None = None,
    city: str | None = None,
) -> SearchRequest:
    if query and query.strip():
        return parse_natural_query(query.strip(), city=city).to_request(city=city)
    if brand and model and part_name:
        return SearchRequest(
            brand=brand.strip(),
            model=model.strip(),
            year=year,
            part_name=part_name.strip(),
            city=city,
        )
    raise ValueError(
        "Укажите запрос одной строкой (query) или поля brand, model и part_name"
    )
