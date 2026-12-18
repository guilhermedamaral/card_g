# Card G

Versão 0.0.1

Jogo web de colecionar cartas com personagens originais.

- **Backend:** FastAPI + SQLite (`backend/`)
- **Frontend:** React + Vite (`frontend/`)

Por enquanto existe só a tela de índice, com links para **LOJA** e **Álbum** (ainda vazias).

## Requisitos

- Python 3.10+
- Node.js 20+

## Rodar o backend

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

A API fica em http://localhost:8000 (documentação em http://localhost:8000/docs).
O banco `card_g.db` é criado sozinho na primeira execução, com o jogador começando com 1 pacote.

## Rodar o frontend

Em outro terminal:

```powershell
cd frontend
npm install
npm run dev
```

Abra http://localhost:5173. O Vite repassa as chamadas `/api` para o backend.
