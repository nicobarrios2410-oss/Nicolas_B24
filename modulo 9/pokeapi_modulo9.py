"""
Módulo 9 - Consultas a la PokeAPI con requests.

Responde las 8 preguntas de la tarea y guarda las respuestas en resultados.txt.
La primera ejecución descarga los datos (tarda unos minutos) y los guarda en
cache_pokemon.json; las siguientes ejecuciones son casi instantáneas.

Supuestos (están también en resultados.txt):
  - Kanto = Pokédex nacional #1-151, Johto = #152-251.
  - Solo se consideran las formas base de cada especie (no megaevoluciones, etc.).
  - Altura en decímetros y peso en hectogramos, tal como los entrega la API.
  - "Legendario" = is_legendary o is_mythical de la especie.
  - "Sin evoluciones" = no tiene preevolución ni evolución (cadena de 1 sola etapa).
"""
import json
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter

try:
    from tqdm import tqdm
except ImportError:  # tqdm es opcional
    tqdm = None

BASE = "https://pokeapi.co/api/v2"
CACHE_FILE = Path("cache_pokemon.json")
RESULTS_FILE = Path("resultados.txt")
KANTO = range(1, 152)
JOHTO = range(152, 252)
STARTER = "charmander"
MAX_WORKERS = 8

session = requests.Session()
session.mount("https://", HTTPAdapter(pool_maxsize=MAX_WORKERS * 2))
session.headers.update({"User-Agent": "modulo9-pokeapi-tarea"})

_lines = []


def out(text=""):
    """Imprime en pantalla y guarda la línea para resultados.txt."""
    print(text)
    _lines.append(text)


# ----------------------------------------------------------------------
# Acceso a la API (errores de red / HTTP, reintentos, paginación)
# ----------------------------------------------------------------------
def get_json(url, retries=4):
    """GET con reintentos. Devuelve None si la URL no existe o falla."""
    for attempt in range(1, retries + 1):
        try:
            resp = session.get(url, timeout=15)
            if resp.status_code == 404:
                return None
            resp.raise_for_status()
            return resp.json()
        except (requests.exceptions.RequestException, ValueError) as exc:
            if attempt == retries:
                print(f"  [!] No se pudo obtener {url}: {exc}")
                return None
            time.sleep(2 ** attempt)  # espera 2, 4, 8 s...
    return None


def list_species_ids():
    """Recorre la lista paginada de especies (campo 'next') y devuelve sus ids."""
    ids = []
    url = f"{BASE}/pokemon-species?limit=500"
    while url:
        page = get_json(url)
        if not page:
            break
        for item in page.get("results", []):
            ids.append(int(item["url"].rstrip("/").split("/")[-1]))
        url = page.get("next")
    return sorted(ids)


def fetch_record(pid):
    """Descarga un Pokémon y su especie y guarda solo los datos necesarios."""
    poke = get_json(f"{BASE}/pokemon/{pid}")
    species = get_json(f"{BASE}/pokemon-species/{pid}")
    if not poke or not species:
        return None
    stats = {s["stat"]["name"]: s["base_stat"] for s in poke.get("stats", [])}
    return {
        "id": pid,
        "name": species["name"],
        "types": [t["type"]["name"] for t in poke.get("types", [])],
        "height": poke.get("height"),          # decímetros
        "weight": poke.get("weight"),          # hectogramos
        "attack": stats.get("attack"),
        "speed": stats.get("speed"),
        "is_legendary": bool(species.get("is_legendary")),
        "is_mythical": bool(species.get("is_mythical")),
        "habitat": (species.get("habitat") or {}).get("name"),  # puede ser None
        "chain_url": (species.get("evolution_chain") or {}).get("url"),
    }


def load_data():
    """Carga los datos desde la caché y descarga solo lo que falte."""
    cache = {}
    if CACHE_FILE.exists():
        try:
            raw = json.loads(CACHE_FILE.read_text(encoding="utf-8"))
            cache = {int(k): v for k, v in raw.items()}
        except (ValueError, OSError):
            cache = {}

    ids = list_species_ids()
    if not ids:
        return []
    missing = [i for i in ids if i not in cache]

    if missing:
        print(f"Descargando {len(missing)} Pokémon (solo la primera vez)...")
        with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
            results = pool.map(fetch_record, missing)
            if tqdm:
                results = tqdm(results, total=len(missing))
            for pid, rec in zip(missing, results):
                if rec:
                    cache[pid] = rec
        CACHE_FILE.write_text(json.dumps(cache), encoding="utf-8")

    skipped = [i for i in ids if i not in cache]
    if skipped:
        print(f"  [!] {len(skipped)} Pokémon no se pudieron descargar (ids: {skipped[:10]}...)")
    return [cache[i] for i in ids if i in cache]


# ----------------------------------------------------------------------
# Evoluciones
# ----------------------------------------------------------------------
def evo_condition(details):
    """Texto corto con la condición de evolución (nivel, objeto, etc.)."""
    if not details:
        return ""
    d = details[0]
    if d.get("min_level"):
        return f" (nivel {d['min_level']})"
    if d.get("item"):
        return f" (con {d['item']['name']})"
    trigger = (d.get("trigger") or {}).get("name")
    return f" ({trigger})" if trigger else ""


def chain_paths(node, acc=None):
    """Devuelve todos los caminos de la cadena evolutiva como texto."""
    acc = (acc or []) + [node["species"]["name"] + evo_condition(node.get("evolution_details"))]
    children = node.get("evolves_to", [])
    if not children:
        return [" -> ".join(acc)]
    paths = []
    for child in children:
        paths += chain_paths(child, acc)
    return paths


def has_no_evolutions(chain_json):
    """True si la cadena tiene una sola etapa (sin preevolución ni evolución)."""
    return not chain_json["chain"].get("evolves_to")


# ----------------------------------------------------------------------
# Preguntas
# ----------------------------------------------------------------------
def q1a(data):
    out("1a) Pokémon de tipo fuego en Kanto")
    fire = [p for p in data if p["id"] in KANTO and "fire" in p["types"]]
    out(f"   Total: {len(fire)}")
    out("   " + ", ".join(p["name"] for p in fire))


def q1b(data):
    out("1b) Pokémon de tipo agua con altura mayor a 10 (decímetros, es decir > 1 m)")
    tall = sorted(
        (p for p in data if "water" in p["types"] and p["height"] and p["height"] > 10),
        key=lambda p: p["height"], reverse=True,
    )
    out(f"   Total: {len(tall)}")
    for p in tall:
        out(f"   - {p['name']} (altura {p['height']})")


def q2a():
    out(f"2a) Cadena evolutiva de {STARTER}")
    species = get_json(f"{BASE}/pokemon-species/{STARTER}")
    chain_url = ((species or {}).get("evolution_chain") or {}).get("url")
    chain = get_json(chain_url) if chain_url else None
    if not chain:
        out("   No se pudo obtener la cadena evolutiva.")
        return
    for path in chain_paths(chain["chain"]):
        out(f"   {path}")


def q2b(data):
    out("2b) Pokémon de tipo eléctrico sin evoluciones")
    electric = [p for p in data if "electric" in p["types"]]
    urls = sorted({p["chain_url"] for p in electric if p["chain_url"]})
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
        chains = dict(zip(urls, pool.map(get_json, urls)))
    result = []
    for p in electric:
        chain = chains.get(p["chain_url"])
        if chain is None:
            continue  # dato incompleto: no se puede afirmar nada
        if has_no_evolutions(chain):
            result.append(p["name"])
    out(f"   Total: {len(result)}")
    out("   " + ", ".join(result))


def q3a(data):
    out("3a) Mayor ataque base en Johto")
    johto = [p for p in data if p["id"] in JOHTO and p["attack"] is not None]
    best = max(p["attack"] for p in johto)
    winners = [p["name"] for p in johto if p["attack"] == best]
    out(f"   {', '.join(winners)} (ataque base {best})")


def q3b(data):
    out("3b) Mayor velocidad entre los no legendarios (ni singulares)")
    pool = [p for p in data
            if p["speed"] is not None and not p["is_legendary"] and not p["is_mythical"]]
    best = max(p["speed"] for p in pool)
    winners = [p["name"] for p in pool if p["speed"] == best]
    out(f"   {', '.join(winners)} (velocidad base {best})")


def q4a(data):
    out("4a) Hábitat más común entre los Pokémon de tipo planta")
    grass = [p for p in data if "grass" in p["types"]]
    counts = Counter(p["habitat"] for p in grass if p["habitat"])
    without = sum(1 for p in grass if not p["habitat"])
    for habitat, n in counts.most_common(3):
        out(f"   {habitat}: {n}")
    out(f"   (Pokémon planta sin hábitat registrado en la API: {without} de {len(grass)})")


def q4b(data):
    out("4b) Pokémon con el menor peso registrado")
    valid = [p for p in data if p["weight"] and p["weight"] > 0]
    lowest = min(p["weight"] for p in valid)
    winners = [p["name"] for p in valid if p["weight"] == lowest]
    out(f"   {', '.join(winners)} (peso {lowest} hg = {lowest / 10} kg)")


def main():
    data = load_data()
    if not data:
        print("No se pudieron obtener datos. Revisa tu conexión a internet.")
        return
    out(f"Pokémon analizados: {len(data)}\n")
    q1a(data); out()
    q1b(data); out()
    q2a(); out()
    q2b(data); out()
    q3a(data); out()
    q3b(data); out()
    q4a(data); out()
    q4b(data)
    RESULTS_FILE.write_text("\n".join(_lines), encoding="utf-8")
    print(f"\nRespuestas guardadas en {RESULTS_FILE}")


if __name__ == "__main__":
    main()
