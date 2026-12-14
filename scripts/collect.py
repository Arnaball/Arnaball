"""Datos públicos del perfil. Si falla una consulta, se conserva la imagen anterior."""

import json
import os
import re
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None  # Un traslado de repositorio exige volver a leer la lista.


_http = build_opener(_NoRedirect())


def _get(path):
    req = Request("https://api.github.com" + path, headers={
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2026-03-10",
        "User-Agent": "Arnaball-Profile",
    })
    if token := os.environ.get("GITHUB_TOKEN"):
        req.add_unredirected_header("Authorization", "Bearer " + token)
    with _http.open(req, timeout=20) as res:
        if res.status != 200:
            raise RuntimeError(f"Respuesta incompleta de GitHub (HTTP {res.status})")
        return json.load(res), res.headers.get("Link", "")


def _commits(path):
    # Sin sha ni author, GitHub cuenta toda la rama predeterminada.
    try:
        page, links = _get(path + "/commits?per_page=1")
    except HTTPError as exc:
        if exc.code == 409 and json.load(exc).get("message", "").lower().rstrip(".") == "git repository is empty":
            return 0
        raise
    if not isinstance(page, list) or len(page) != 1 or not page[0].get("sha"):
        raise ValueError(f"Historial incompleto en {path}")
    if not links:
        return 1
    # Con un elemento por página, la última página indica el total.
    last = re.search(r'<([^>]+)>;\s*rel="last"', links)
    if not last:
        raise ValueError(f"Falta la última página del historial en {path}")
    query = parse_qs(urlsplit(last[1]).query)
    count = int(query["page"][0])
    if count < 1 or query.get("per_page", ["1"]) != ["1"]:
        raise ValueError(f"Paginación inválida en {path}")
    return count


def _languages(path):
    sizes, _ = _get(path + "/languages")
    if not isinstance(sizes, dict) or any(
        not key or type(size) is not int or size <= 0 for key, size in sizes.items()
    ):
        raise ValueError(f"Reparto de lenguajes inválido en {path}")
    total = sum(sizes.values())
    return {name: 100 * size / total for name, size in sizes.items()}


def collect(owner: str) -> list[dict]:
    """Devuelve proyectos propios con sus porcentajes de bytes, sin redondear."""
    if not re.fullmatch(r"[A-Za-z0-9-]+", owner):
        raise ValueError("Nombre de cuenta inválido")
    user, _ = _get(f"/users/{owner}")
    expected = user["public_repos"]
    if type(expected) is not int or expected < 1:
        raise ValueError("No hay repositorios públicos que mostrar")
    repos = {}
    for page in range(1, (expected + 99) // 100 + 1):
        batch, _ = _get(f"/users/{owner}/repos?type=owner&sort=full_name&per_page=100&page={page}")
        if not isinstance(batch, list):
            raise ValueError("Respuesta de repositorios inválida")
        for repo in batch:
            if repo["private"] is not False or repo.get("visibility", "public") != "public":
                continue
            if repo["owner"]["login"].casefold() != owner.casefold():
                continue
            repos[repo["name"].casefold()] = repo
    # También detecta duplicados entre páginas si la lista cambia durante la lectura.
    if len(repos) != expected:
        raise ValueError("La lista de repositorios públicos está incompleta")

    result = []
    for key, repo in repos.items():
        if repo["fork"] is True or key == owner.casefold():
            continue
        name, forks = repo["name"], repo["forks_count"]
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", name) or name in (".", ".."):
            raise ValueError("Nombre de repositorio inválido")
        if repo["fork"] is not False or type(forks) is not int or forks < 0:
            raise ValueError(f"Metadatos incompletos en {name}")
        path = f"/repos/{owner}/{name}"
        commits = _commits(path)
        languages = _languages(path) if commits else {}
        if not languages and repo.get("language"):
            raise ValueError(f"Faltan datos de lenguajes en {name}")
        result.append(dict(name=name, commits=commits, forks=forks, languages=languages))
    if not result:
        raise ValueError("No hay proyectos propios que mostrar")
    return result
