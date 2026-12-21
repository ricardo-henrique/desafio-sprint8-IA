import re
from dataclasses import dataclass, field


@dataclass
class PseudonymizationResult:
    text: str
    mapping: dict[str, str]


@dataclass
class Pseudonymizer:
    organization_id: str
    counters: dict[str, int] = field(default_factory=dict)
    mapping: dict[str, str] = field(default_factory=dict)

    patterns: dict[str, re.Pattern[str]] = field(
        init=False,
        default_factory=lambda: {
            "EMAIL": re.compile(
                r"(?<![\w.+-])[\w.+-]+@[\w-]+(?:\.[\w-]+)+", re.IGNORECASE
            ),
            "CPF": re.compile(r"(?<!\d)\d{3}[.]?\d{3}[.]?\d{3}-?\d{2}(?!\d)"),
            "CNPJ": re.compile(r"(?<!\d)\d{2}[.]?\d{3}[.]?\d{3}/?\d{4}-?\d{2}(?!\d)"),
            "PHONE": re.compile(
                r"(?<!\d)(?:\+55\s*)?(?:\(?\d{2}\)?\s*)?(?:9\d{4}|\d{4})-?\d{4}(?!\d)"
            ),
            "ADDRESS": re.compile(
                r"(?i)(?:Rua|Avenida|Av\.?|Alameda|Praça|Travessa)\s+[^,;\n]{3,80}?(?:,\s*(?:n(?:[°.º]?|úmero)?\.?\s*)?\d{1,5})?"
            ),
        },
    )

    def _replacement(self, category: str, original: str) -> str:
        existing = self.mapping.get(f"{category}:{original}")
        if existing:
            return existing

        index = self.counters.get(category, 0) + 1
        self.counters[category] = index
        placeholder = f"[{category}_{index:03d}]"
        self.mapping[f"{category}:{original}"] = placeholder
        return placeholder

    def pseudonymize(self, text: str) -> PseudonymizationResult:
        result = text

        for category in ("CNPJ", "CPF", "EMAIL", "PHONE", "ADDRESS"):
            pattern = self.patterns[category]
            result = pattern.sub(
                lambda match, category=category: self._replacement(
                    category, match.group(0)
                ),
                result,
            )

        return PseudonymizationResult(text=result, mapping=dict(self.mapping))
