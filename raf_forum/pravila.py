"""Pravila za komentare i nivoe članova."""

MIN_DUZINA = 3
MAKS_DUZINA = 100


class NeispravanKomentar(ValueError):
    """Komentar nema od 3 do 100 znakova."""


def proveri_komentar(tekst):
    """Vraća tekst bez razmaka na krajevima ili podiže izuzetak."""
    if not MIN_DUZINA <= len(tekst) <= MAKS_DUZINA:
        raise NeispravanKomentar("Komentar mora imati od 3 do 100 znakova.")
    return tekst.strip()


def nivo(broj_komentara):
    """Vraća nivo člana prema broju komentara."""
    if broj_komentara < 0:
        raise ValueError("Broj komentara ne može biti negativan.")
    if broj_komentara > 50:
        return "Ekspert"
    if broj_komentara >= 10:
        return "Član"
    return "Početnik"
