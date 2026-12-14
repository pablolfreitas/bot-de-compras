# Bot de compras

Busca preços de produtos. Por enquanto: **Mercado Livre** (API oficial).

## 1. Criar o app no Mercado Livre (uma vez só)

A API do ML exige token até para buscar. O app é grátis:

1. Entre em https://developers.mercadolivre.com.br/devcenter com sua conta do ML.
2. Clique em **Criar nova aplicação**.
3. Preencha nome e descrição (qualquer coisa, ex.: "bot de preços").
4. **URI de redirect**: `https://localhost` (não é usada, mas é obrigatória).
5. Escopos: marque **leitura**.
6. Salve e copie o **Client ID** (App ID) e o **Client Secret** (Chave secreta).

## 2. Configurar

```powershell
pip install -r requirements.txt
copy .env.example .env
```

Abra o `.env` e cole o Client ID e o Client Secret.

## 3. Usar

```powershell
python buscar.py "air fryer 5l"
python buscar.py "air fryer 5l" --ordem preco --limite 10
python buscar.py "air fryer 5l" --csv resultados.csv
```
