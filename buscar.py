"""Busca preços de um produto e mostra uma tabela.

Exemplos:
    python buscar.py "air fryer 5l"
    python buscar.py "air fryer 5l" --ordem preco --limite 10
    python buscar.py "air fryer 5l" --csv resultados.csv
"""

import argparse
import csv
import sys

from lojas import mercadolivre

sys.stdout.reconfigure(encoding="utf-8")


def brl(valor) -> str:
    if valor is None:
        return ""
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def main() -> int:
    p = argparse.ArgumentParser(description="Busca preços no Mercado Livre")
    p.add_argument("termo", help='o que procurar, ex.: "air fryer 5l"')
    p.add_argument("--limite", type=int, default=20)
    p.add_argument("--ordem", choices=["relevancia", "preco"], default="relevancia")
    p.add_argument("--csv", help="salvar resultados neste arquivo CSV")
    args = p.parse_args()

    try:
        ofertas = mercadolivre.buscar(args.termo, args.limite, args.ordem)
    except mercadolivre.ErroML as e:
        print(f"Erro: {e}", file=sys.stderr)
        return 1

    if not ofertas:
        print("Nenhum resultado.")
        return 0

    for i, o in enumerate(ofertas, 1):
        desconto = ""
        if o.preco_original and o.preco_original > o.preco:
            desconto = f" (de {brl(o.preco_original)})"
        frete = " | frete grátis" if o.frete_gratis else ""
        print(f"{i:>2}. {brl(o.preco)}{desconto}{frete}")
        print(f"    {o.titulo[:90]}")
        print(f"    {o.link}")

    if args.csv:
        with open(args.csv, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list(ofertas[0].dict().keys()), delimiter=";")
            w.writeheader()
            for o in ofertas:
                w.writerow(o.dict())
        print(f"\nSalvo em {args.csv}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
