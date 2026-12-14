"""Busca de preços no Mercado Livre via API oficial.

A API exige token OAuth para quase tudo. Usamos o fluxo client_credentials
(token do próprio app, sem login de usuário), que dura ~6h e fica em cache.

Estratégia de busca:
1. /sites/MLB/search  -> busca completa (anúncios), igual ao site.
2. Se o ML bloquear (403), cai para /products/search (catálogo) e pega
   os preços dos anúncios de cada produto em /products/{id}/items.
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, asdict
from pathlib import Path

import requests

API = "https://api.mercadolibre.com"
SITE = "MLB"
RAIZ = Path(__file__).resolve().parent.parent
CACHE_TOKEN = RAIZ / ".token_ml.json"


@dataclass
class Oferta:
    loja: str
    titulo: str
    preco: float
    preco_original: float | None
    frete_gratis: bool | None
    condicao: str | None
    link: str
    id: str

    def dict(self) -> dict:
        return asdict(self)


class ErroML(Exception):
    pass


def _carregar_env() -> None:
    """Lê o .env da raiz do projeto (sem depender de python-dotenv)."""
    arq = RAIZ / ".env"
    if not arq.exists():
        return
    for linha in arq.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if not linha or linha.startswith("#") or "=" not in linha:
            continue
        chave, valor = linha.split("=", 1)
        os.environ.setdefault(chave.strip(), valor.strip().strip('"').strip("'"))


def obter_token(sessao: requests.Session) -> str:
    if CACHE_TOKEN.exists():
        dados = json.loads(CACHE_TOKEN.read_text(encoding="utf-8"))
        if dados.get("expira_em", 0) > time.time() + 60:
            return dados["access_token"]

    _carregar_env()
    client_id = os.environ.get("ML_CLIENT_ID")
    client_secret = os.environ.get("ML_CLIENT_SECRET")
    if not client_id or not client_secret:
        raise ErroML(
            "Faltam ML_CLIENT_ID e ML_CLIENT_SECRET no arquivo .env "
            "(veja o README para criar o app no Mercado Livre)."
        )

    r = sessao.post(
        f"{API}/oauth/token",
        data={
            "grant_type": "client_credentials",
            "client_id": client_id,
            "client_secret": client_secret,
        },
        headers={"Accept": "application/json"},
        timeout=20,
    )
    if r.status_code != 200:
        raise ErroML(f"Falha ao obter token ({r.status_code}): {r.text[:300]}")
    dados = r.json()
    CACHE_TOKEN.write_text(
        json.dumps(
            {
                "access_token": dados["access_token"],
                "expira_em": time.time() + int(dados.get("expires_in", 21600)),
            }
        ),
        encoding="utf-8",
    )
    return dados["access_token"]


def _get(sessao: requests.Session, caminho: str, params: dict | None = None) -> requests.Response:
    return sessao.get(f"{API}{caminho}", params=params, timeout=20)


def _busca_anuncios(sessao, termo, limite, ordem) -> list[Oferta] | None:
    params = {"q": termo, "limit": min(limite, 50)}
    if ordem == "preco":
        params["sort"] = "price_asc"
    r = _get(sessao, f"/sites/{SITE}/search", params)
    if r.status_code == 403:
        return None  # bloqueado para este app -> usar catálogo
    if r.status_code != 200:
        raise ErroML(f"Erro na busca ({r.status_code}): {r.text[:300]}")

    ofertas = []
    for it in r.json().get("results", []):
        ofertas.append(
            Oferta(
                loja="Mercado Livre",
                titulo=it.get("title", ""),
                preco=float(it.get("price") or 0),
                preco_original=it.get("original_price"),
                frete_gratis=(it.get("shipping") or {}).get("free_shipping"),
                condicao=it.get("condition"),
                link=it.get("permalink", ""),
                id=it.get("id", ""),
            )
        )
    return ofertas


def _busca_catalogo(sessao, termo, limite) -> list[Oferta]:
    r = _get(
        sessao,
        "/products/search",
        {"status": "active", "site_id": SITE, "q": termo, "limit": min(limite, 50)},
    )
    if r.status_code != 200:
        raise ErroML(f"Erro na busca de catálogo ({r.status_code}): {r.text[:300]}")

    ofertas = []
    for prod in r.json().get("results", [])[:limite]:
        pid = prod.get("id")
        if not pid:
            continue
        ri = _get(sessao, f"/products/{pid}/items", {"limit": 5})
        if ri.status_code != 200:
            continue
        itens = ri.json().get("results", [])
        if not itens:
            continue
        melhor = min(itens, key=lambda i: i.get("price") or float("inf"))
        ofertas.append(
            Oferta(
                loja="Mercado Livre",
                titulo=prod.get("name", ""),
                preco=float(melhor.get("price") or 0),
                preco_original=melhor.get("original_price"),
                frete_gratis=(melhor.get("shipping") or {}).get("free_shipping"),
                condicao=melhor.get("condition"),
                link=f"https://www.mercadolivre.com.br/p/{pid}",
                id=melhor.get("item_id", pid),
            )
        )
    return ofertas


def buscar(termo: str, limite: int = 20, ordem: str = "relevancia") -> list[Oferta]:
    sessao = requests.Session()
    sessao.headers["Authorization"] = f"Bearer {obter_token(sessao)}"

    ofertas = _busca_anuncios(sessao, termo, limite, ordem)
    if ofertas is None:
        ofertas = _busca_catalogo(sessao, termo, limite)

    ofertas = [o for o in ofertas if o.preco > 0]
    if ordem == "preco":
        ofertas.sort(key=lambda o: o.preco)
    return ofertas[:limite]
