"use strict";

const PO_STRANI = 10;
const MIN_DUZINA = 3;
const MAKS_DUZINA = 100;

const el = (id) => document.getElementById(id);

const skladiste = {
  citaj: (kljuc) => JSON.parse(localStorage.getItem(`forum_${kljuc}`)),
  pisi: (kljuc, vrednost) =>
    localStorage.setItem(`forum_${kljuc}`, JSON.stringify(vrednost)),
  brisi: (kljuc) => localStorage.removeItem(`forum_${kljuc}`),
};

const sesija = () => skladiste.citaj("sesija");

async function api(putanja, telo) {
  const opcije = telo && {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(telo),
  };
  const odgovor = await fetch(API_URL + putanja, opcije || {});
  const podaci = await odgovor.json();
  if (!odgovor.ok) {
    const greska = new Error(podaci.message);
    greska.status = odgovor.status;
    throw greska;
  }
  return podaci;
}

function pokreniNavigaciju() {
  el("pozdrav").textContent = `Zdravo, ${sesija().ime}`;
  el("odjava").addEventListener("click", () => {
    skladiste.brisi("sesija");
    location.href = "index.html";
  });
}

function prijava() {
  if (sesija()) {
    location.replace("objave.html");
    return;
  }
  el("forma-prijava").addEventListener("submit", async (dogadjaj) => {
    dogadjaj.preventDefault();
    const username = el("korisnicko-ime").value.trim();
    const password = el("lozinka").value;
    el("greska").textContent = "";
    if (!username || !password) {
      el("greska").textContent = "Unesite korisničko ime i lozinku.";
      return;
    }
    try {
      const korisnik = await api("/auth/login", { username, password });
      skladiste.pisi("sesija", { id: korisnik.id, ime: korisnik.firstName });
      location.href = "objave.html";
    } catch (greska) {
      el("greska").textContent = greska.status
        ? "Pogrešno korisničko ime ili lozinka."
        : "Servis trenutno nije dostupan.";
    }
  });
}

function karticaObjave(objava) {
  const kartica = document.createElement("article");
  kartica.className = "objava";
  kartica.dataset.objavaId = objava.id;
  const naslov = document.createElement("a");
  naslov.className = "naziv";
  naslov.href = `objava.html?id=${objava.id}`;
  naslov.textContent = objava.title;
  const pregledi = document.createElement("p");
  pregledi.className = "stanje pregledi";
  pregledi.textContent = `Pregleda: ${objava.views}`;
  kartica.append(naslov, pregledi);
  return kartica;
}

function objave() {
  const SORTIRANJE = {
    naslov: "title&order=asc",
    pregledi: "views&order=asc",
  };
  let upit = "";

  async function ucitaj() {
    el("ucitavanje").hidden = false;
    el("greska").textContent = "";
    el("objave").replaceChildren();
    const parametri = [`limit=${PO_STRANI}`, "select=title,views"];
    if (upit) parametri.push(`q=${encodeURIComponent(upit)}`);
    const sort = el("sortiranje").value;
    if (sort) parametri.push(`sortBy=${SORTIRANJE[sort]}`);
    const putanja = upit ? "/posts/search" : "/posts";
    try {
      const podaci = await api(`${putanja}?${parametri.join("&")}`);
      el("objave").replaceChildren(...podaci.posts.map(karticaObjave));
      if (!podaci.total) el("greska").textContent = "Nema rezultata.";
    } catch {
      el("greska").textContent = "Objave trenutno nisu dostupne.";
    }
    el("ucitavanje").hidden = true;
  }

  el("forma-pretraga").addEventListener("submit", (dogadjaj) => {
    dogadjaj.preventDefault();
    upit = el("pretraga").value.trim();
    ucitaj();
  });
  el("sortiranje").addEventListener("change", ucitaj);
  ucitaj();
}

function redKomentara(komentar) {
  const li = document.createElement("li");
  li.className = "komentar";
  li.textContent = komentar.body;
  return li;
}

async function objava() {
  const id = Number(new URLSearchParams(location.search).get("id"));
  let podaci;
  let komentari;
  try {
    podaci = await api(`/posts/${id}`);
    komentari = await api(`/comments/post/${id}`);
  } catch (greska) {
    el("ucitavanje").hidden = true;
    el("greska").textContent =
      greska.status === 404
        ? "Objava ne postoji."
        : "Objava trenutno nije dostupna.";
    return;
  }
  el("ucitavanje").hidden = true;
  el("naslov").textContent = podaci.title;
  el("tekst-objave").textContent = podaci.body;
  el("broj-komentara").textContent = komentari.total;
  el("komentari").replaceChildren(...komentari.comments.map(redKomentara));
  el("detalji").hidden = false;

  el("forma-komentar").addEventListener("submit", async (dogadjaj) => {
    dogadjaj.preventDefault();
    const tekst = el("komentar").value.trim();
    el("poruka").textContent = "";
    el("greska").textContent = "";
    if (tekst.length < MIN_DUZINA || tekst.length > MAKS_DUZINA) {
      el("greska").textContent = "Komentar mora imati od 3 do 100 znakova.";
      return;
    }
    try {
      const novi = await api("/comments/add", {
        body: tekst,
        postId: id,
        userId: sesija().id,
      });
      el("komentari").append(redKomentara(novi));
      el("komentar").value = "";
      el("pravila").checked = false;
      el("poruka").textContent = "Komentar je objavljen.";
    } catch {
      el("greska").textContent = "Komentar nije objavljen. Pokušajte ponovo.";
    }
  });
}

const STRANE = { objave, objava };
const ime = document.body.dataset.strana;
if (ime === "prijava") {
  prijava();
} else if (!sesija()) {
  location.replace("index.html");
} else {
  pokreniNavigaciju();
  STRANE[ime]();
}
