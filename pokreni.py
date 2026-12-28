"""Pokreće web aplikaciju RAF Forum na http://localhost:8000.

    python pokreni.py             web koristi javni API https://dummyjson.com
    python pokreni.py --rezerva   web koristi lokalni rezervni API
                                  (http://localhost:8000/api)

Rezervni API služi samo kada DummyJSON ili internet nisu dostupni. Podržava
endpoint-e koji se koriste na času, sa istim odgovorima i status kodovima.
Zaustavljanje: Ctrl+C.
"""

import argparse
import base64
import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

KOREN = Path(__file__).parent
JAVNI_API = "https://dummyjson.com"
PODACI = json.loads(
    (KOREN / "rezerva" / "podaci.json").read_text(encoding="utf-8")
)
OBJAVE = PODACI["posts"]
KOMENTARI = PODACI["comments"]
KORISNICI = PODACI["users"]


class ApiGreska(Exception):
    def __init__(self, status, poruka):
        super().__init__(poruka)
        self.status = status
        self.poruka = poruka


def javni_podaci(korisnik):
    return {k: v for k, v in korisnik.items() if k != "password"}


def broj(vrednost, naziv):
    try:
        rezultat = int(vrednost)
    except ValueError:
        rezultat = -1
    if rezultat < 0:
        raise ApiGreska(
            400, f"Invalid '{naziv}' - should be a positive number"
        )
    return rezultat


def kljuc_sortiranja(stavka, polje):
    vrednost = stavka.get(polje, "")
    return vrednost.lower() if isinstance(vrednost, str) else vrednost


def lista(naziv, stavke, upit):
    """sort -> skip -> limit -> select, kao na DummyJSON-u."""
    limit = broj(upit.get("limit", "30"), "limit")
    skip = broj(upit.get("skip", "0"), "skip")
    ukupno = len(stavke)
    if upit.get("sortBy"):
        redosled = upit.get("order", "asc").lower()
        if redosled not in ("asc", "desc"):
            raise ApiGreska(
                400, "Invalid 'order' - should be either 'asc' or 'desc'"
            )
        stavke = sorted(
            stavke,
            key=lambda s: kljuc_sortiranja(s, upit["sortBy"]),
            reverse=redosled == "desc",
        )
    stavke = stavke[skip:]
    if limit:
        stavke = stavke[:limit]
    if upit.get("select"):
        polja = ["id", *upit["select"].split(",")]
        stavke = [{k: s[k] for k in polja if k in s} for s in stavke]
    return {
        naziv: stavke,
        "total": ukupno,
        "skip": skip,
        "limit": len(stavke),
    }


def nadji(stavke, stavka_id, naziv):
    for stavka in stavke:
        if str(stavka["id"]) == str(stavka_id):
            return dict(stavka)
    raise ApiGreska(404, f"{naziv} with id '{stavka_id}' not found")


def prijava(telo):
    ime, lozinka = telo.get("username"), telo.get("password")
    if not ime or not lozinka:
        raise ApiGreska(400, "Username and password required")
    for korisnik in KORISNICI:
        if (
            korisnik["username"].lower() == str(ime).lower()
            and korisnik["password"] == lozinka
        ):
            token = base64.urlsafe_b64encode(
                f"rezerva:{korisnik['id']}".encode()
            ).decode()
            return {
                "accessToken": token,
                "refreshToken": token,
                **javni_podaci(korisnik),
            }
    raise ApiGreska(400, "Invalid credentials")


def trenutni_korisnik(zaglavlje):
    if not zaglavlje:
        raise ApiGreska(401, "Access Token is required")
    try:
        token = zaglavlje.removeprefix("Bearer ")
        sadrzaj = base64.urlsafe_b64decode(token).decode()
        korisnik_id = int(sadrzaj.removeprefix("rezerva:"))
        return next(
            javni_podaci(k) for k in KORISNICI if k["id"] == korisnik_id
        )
    except (ValueError, StopIteration):
        raise ApiGreska(401, "Invalid/Expired Token!") from None


def novi_komentar(telo):
    tekst = telo.get("body")
    if not tekst or not isinstance(tekst, str):
        raise ApiGreska(400, "Invalid comment body")
    nadji(OBJAVE, telo.get("postId"), "Post")
    korisnik = nadji(KORISNICI, telo.get("userId"), "User")
    return {
        "id": len(KOMENTARI) + 1,
        "body": tekst,
        "postId": telo["postId"],
        "user": {
            "id": korisnik["id"],
            "username": korisnik["username"],
            "fullName": f"{korisnik['firstName']} {korisnik['lastName']}",
        },
    }


def procitaj(putanja, upit, zaglavlje):
    """Odgovori na GET zahteve."""
    if putanja == "/auth/me":
        return trenutni_korisnik(zaglavlje)
    if putanja == "/posts":
        return lista("posts", OBJAVE, upit)
    if putanja == "/posts/search":
        q = upit.get("q", "").strip().lower()
        nadjene = [o for o in OBJAVE if q in o["body"].lower()]
        return lista("posts", nadjene, upit)
    kraj = putanja.rsplit("/", 1)[1]
    if putanja == f"/posts/{kraj}":
        return nadji(OBJAVE, kraj, "Post")
    if putanja == f"/comments/post/{kraj}":
        nadji(OBJAVE, kraj, "Post")
        izabrani = [k for k in KOMENTARI if str(k["postId"]) == kraj]
        return lista("comments", izabrani, upit)
    raise ApiGreska(404, "Not found")


def obradi(metod, putanja, upit, telo, zaglavlje):
    """Vraća (status, odgovor) za jedan API poziv."""
    if metod == "GET":
        return 200, procitaj(putanja, upit, zaglavlje)
    if putanja == "/auth/login":
        return 200, prijava(telo)
    if putanja == "/comments/add":
        return 201, novi_komentar(telo)
    raise ApiGreska(404, "Not found")


class Server(SimpleHTTPRequestHandler):
    def __init__(self, *args, rezerva=False, **kwargs):
        self.rezerva = rezerva
        super().__init__(*args, directory=str(KOREN / "web"), **kwargs)

    def do_GET(self):
        putanja = urlparse(self.path).path
        if putanja == "/podesavanja.js":
            url = "/api" if self.rezerva else JAVNI_API
            self._posalji(
                200,
                f'const API_URL = "{url}";\n'.encode(),
                "text/javascript",
            )
        elif putanja.startswith("/api/"):
            self._api("GET")
        else:
            super().do_GET()

    def do_POST(self):
        self._api("POST")

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *args):
        pass

    def _api(self, metod):
        url = urlparse(self.path)
        try:
            if not self.rezerva or not url.path.startswith("/api/"):
                raise ApiGreska(404, "Not found")
            duzina = int(self.headers.get("Content-Length") or 0)
            telo = json.loads(self.rfile.read(duzina) or b"{}")
            upit = {k: v[0] for k, v in parse_qs(url.query).items()}
            status, odgovor = obradi(
                metod,
                unquote(url.path.removeprefix("/api")),
                upit,
                telo,
                self.headers.get("Authorization"),
            )
        except ApiGreska as greska:
            status, odgovor = greska.status, {"message": greska.poruka}
        self._posalji(
            status, json.dumps(odgovor).encode(), "application/json"
        )

    def _posalji(self, status, sadrzaj, tip):
        self.send_response(status)
        self.send_header("Content-Type", f"{tip}; charset=utf-8")
        self.send_header("Content-Length", str(len(sadrzaj)))
        self.end_headers()
        self.wfile.write(sadrzaj)


def main():
    parser = argparse.ArgumentParser(description="RAF Forum")
    parser.add_argument("--rezerva", action="store_true")
    parser.add_argument("--port", type=int, default=8000)
    opcije = parser.parse_args()
    server = ThreadingHTTPServer(
        ("127.0.0.1", opcije.port),
        partial(Server, rezerva=opcije.rezerva),
    )
    adresa = f"http://localhost:{opcije.port}"
    print(f"Web aplikacija: {adresa}")
    print(f"API: {adresa + '/api' if opcije.rezerva else JAVNI_API}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Server je zaustavljen.")


if __name__ == "__main__":
    main()
