"""Objavljivanje komentara."""

from raf_forum.pravila import proveri_komentar


class ServisKomentara:
    """Proverava komentar i šalje ga API-ju."""

    def __init__(self, api):
        self.api = api

    def objavi(self, korisnik_id, objava_id, tekst):
        """Objavljuje komentar i vraća njegov ID."""
        ispravan = proveri_komentar(tekst)
        return self.api.dodaj_komentar(ispravan, objava_id, korisnik_id)
