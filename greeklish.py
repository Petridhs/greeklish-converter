#!/usr/bin/env python3
"""Μετατροπέας greeklish <-> ελληνικά.

Χρήση:
    python greeklish.py "kalimera kosme"
    python greeklish.py --reverse "καλημέρα κόσμε"
    echo "ti kaneis" | python greeklish.py
"""

import argparse
import re
import sys

# Διψήφιοι συνδυασμοί: ελέγχονται πρώτοι.
DIGRAPHS = {
    "th": "θ",
    "ps": "ψ",
    "ks": "ξ",
    "ch": "χ",
}

# Μονά γράμματα (και αριθμοί που χρησιμοποιούνται συχνά στο greeklish).
SINGLES = {
    "a": "α", "b": "β", "g": "γ", "d": "δ", "e": "ε", "z": "ζ",
    "h": "η", "i": "ι", "k": "κ", "l": "λ", "m": "μ", "n": "ν",
    "x": "χ", "o": "ο", "p": "π", "r": "ρ", "s": "σ", "t": "τ",
    "y": "υ", "f": "φ", "w": "ω", "u": "υ", "v": "β", "c": "κ",
    "j": "τζ", "q": "κ",
    "8": "θ", "3": "ε",
}

# Αντίστροφος πίνακας: ελληνικά -> greeklish.
GREEK_TO_LATIN = {
    "α": "a", "β": "v", "γ": "g", "δ": "d", "ε": "e", "ζ": "z",
    "η": "i", "θ": "th", "ι": "i", "κ": "k", "λ": "l", "μ": "m",
    "ν": "n", "ξ": "ks", "ο": "o", "π": "p", "ρ": "r", "σ": "s",
    "ς": "s", "τ": "t", "υ": "y", "φ": "f", "χ": "ch", "ψ": "ps",
    "ω": "o",
    # Τονούμενα και διαλυτικά
    "ά": "a", "έ": "e", "ή": "i", "ί": "i", "ό": "o", "ύ": "y",
    "ώ": "o", "ϊ": "i", "ϋ": "y", "ΐ": "i", "ΰ": "y",
}


# Λεξικό κοινών λέξεων με σωστή ορθογραφία και τόνους.
# Το greeklish είναι διφορούμενο, οπότε οι λέξεις εδώ έχουν προτεραιότητα.
# Μπορείς να προσθέσεις κι άλλες!
WORDS = {
    "kalimera": "καλημέρα",
    "kalispera": "καλησπέρα",
    "kalinixta": "καληνύχτα",
    "efxaristo": "ευχαριστώ",
    "efharisto": "ευχαριστώ",
    "parakalo": "παρακαλώ",
    "ti": "τι",
    "kaneis": "κάνεις",
    "kanete": "κάνετε",
    "poly": "πολύ",
    "polu": "πολύ",
    "ne": "ναι",
    "nai": "ναι",
    "oxi": "όχι",
    "kosme": "κόσμε",
    "kosmos": "κόσμος",
    "ellada": "Ελλάδα",
    "thessaloniki": "Θεσσαλονίκη",
    "athina": "Αθήνα",
    "den": "δεν",
    "exo": "έχω",
    "thelo": "θέλω",
    "mou": "μου",
    "sou": "σου",
    "kai": "και",
    "gia": "για",
    "me": "με",
    "se": "σε",
    "na": "να",
    "to": "το",
    "ta": "τα",
}


def _apply_case(source: str, target: str) -> str:
    """Κρατά τα κεφαλαία του αρχικού γράμματος."""
    return target.upper() if source.isupper() else target


def to_greek(text: str) -> str:
    """Μετατρέπει greeklish σε ελληνικά.

    Πρώτα ψάχνει κάθε λέξη στο λεξικό WORDS (σωστοί τόνοι/ορθογραφία),
    αλλιώς εφαρμόζει τους κανόνες γράμμα-προς-γράμμα (χωρίς τόνους).
    """
    def convert_word(match: "re.Match") -> str:
        word = match.group(0)
        known = WORDS.get(word.lower())
        if known:
            if word.isupper() and len(word) > 1:
                return known.upper()
            if word[0].isupper():
                return known[0].upper() + known[1:]
            return known
        return _rules_to_greek(word)

    return re.sub(r"[A-Za-z0-9]+", convert_word, text)


def _rules_to_greek(text: str) -> str:
    """Μετατροπή με κανόνες, χωρίς λεξικό."""
    # Συνηθισμένοι συνδυασμοί: af/ef/av/ev -> αυ/ευ
    text = re.sub(r"(?i)([ae])([fv])(?=[aeiouyhw])", lambda m: m.group(1) + "\x00", text)
    text = re.sub(r"(?i)([ae])f(?=[kptsxfch])", lambda m: m.group(1) + "\x00", text)
    out = []
    i = 0
    while i < len(text):
        pair = text[i:i + 2]
        if pair.lower() in DIGRAPHS:
            out.append(_apply_case(pair[0], DIGRAPHS[pair.lower()]))
            i += 2
            continue
        ch = text[i]
        if ch == "\x00":
            out.append("υ")
            i += 1
            continue
        mapped = SINGLES.get(ch.lower())
        out.append(_apply_case(ch, mapped) if mapped else ch)
        i += 1
    result = "".join(out)
    return _fix_final_sigma(result)


def _fix_final_sigma(text: str) -> str:
    """Το σ στο τέλος λέξης γίνεται ς."""
    chars = list(text)
    for idx, c in enumerate(chars):
        if c == "σ":
            next_is_letter = idx + 1 < len(chars) and chars[idx + 1].isalpha()
            if not next_is_letter:
                chars[idx] = "ς"
    return "".join(chars)


def to_greeklish(text: str) -> str:
    """Μετατρέπει ελληνικά σε greeklish."""
    out = []
    for ch in text:
        mapped = GREEK_TO_LATIN.get(ch.lower())
        out.append(_apply_case(ch, mapped) if mapped else ch)
    return "".join(out)


def main() -> None:
    parser = argparse.ArgumentParser(description="Μετατροπέας greeklish <-> ελληνικά")
    parser.add_argument("text", nargs="*", help="Κείμενο (αλλιώς διαβάζει από stdin)")
    parser.add_argument("-r", "--reverse", action="store_true",
                        help="Ελληνικά -> greeklish")
    args = parser.parse_args()

    text = " ".join(args.text) if args.text else sys.stdin.read().rstrip("\n")
    print(to_greeklish(text) if args.reverse else to_greek(text))


if __name__ == "__main__":
    main()
