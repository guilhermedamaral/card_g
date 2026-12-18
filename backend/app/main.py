import random
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from .database import IMAGENS, TIERS, adicionar_carta, elo_por_copias, get_connection, init_db

JOGADOR_ID = 1
MAX_POR_VEZ = 10  # quantos pacotes dá para comprar ou abrir de uma vez


def atualizar_moedas(conn) -> dict:
    """Soma nas moedas a renda das cartas desde a última coleta e devolve o jogador."""
    jogador = conn.execute("SELECT * FROM jogador WHERE id = ?", (JOGADOR_ID,)).fetchone()
    renda = conn.execute(
        "SELECT COALESCE(SUM(renda), 0) FROM carta_jogador WHERE jogador_id = ?", (JOGADOR_ID,)
    ).fetchone()[0]
    pacotes = conn.execute(
        "SELECT COALESCE(SUM(quantidade), 0) FROM pacote_jogador WHERE jogador_id = ?",
        (JOGADOR_ID,),
    ).fetchone()[0]
    segundos = int(time.time() - jogador["ultima_coleta"])
    moedas = jogador["moedas"]
    if segundos > 0:
        moedas += segundos * renda
        conn.execute(
            "UPDATE jogador SET moedas = ?, ultima_coleta = ultima_coleta + ? WHERE id = ?",
            (moedas, segundos, JOGADOR_ID),
        )
    return {"moedas": moedas, "pacotes": pacotes, "renda_por_segundo": renda}


def montar_carta(row) -> dict:
    """Carta do jogador com a sigla do tier e o progresso até o próximo elo."""
    carta = dict(row)
    carta["tier_sigla"] = TIERS.get(carta["tier"], "?")
    carta["imagem"] = IMAGENS.get(carta["id"])
    e = elo_por_copias(carta["copias"])
    carta["multiplicador"] = e["multiplicador"]
    carta["proximo_elo"] = e["proximo_elo"]
    carta["copias_proximo_elo"] = e["copias_proximo_elo"]
    return carta


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Card G", version="0.0.1", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/jogador")
def jogador():
    with get_connection() as conn:
        return atualizar_moedas(conn)


@app.get("/api/loja")
def loja():
    """Pacotes à venda."""
    with get_connection() as conn:
        pacotes = conn.execute("SELECT * FROM pacote ORDER BY valor").fetchall()
    return [dict(p) for p in pacotes]


@app.post("/api/loja/comprar/{pacote_id}")
def comprar_pacote(pacote_id: int, quantidade: int = Query(1, ge=1, le=MAX_POR_VEZ)):
    with get_connection() as conn:
        pacote = conn.execute("SELECT * FROM pacote WHERE id = ?", (pacote_id,)).fetchone()
        if pacote is None:
            raise HTTPException(status_code=404, detail="Pacote não existe.")
        jogador = atualizar_moedas(conn)
        custo = pacote["valor"] * quantidade
        if jogador["moedas"] < custo:
            raise HTTPException(status_code=400, detail="Moedas insuficientes.")
        conn.execute("UPDATE jogador SET moedas = moedas - ? WHERE id = ?", (custo, JOGADOR_ID))
        conn.execute(
            """
            INSERT INTO pacote_jogador (jogador_id, pacote_id, quantidade) VALUES (?, ?, ?)
            ON CONFLICT (jogador_id, pacote_id) DO UPDATE SET quantidade = quantidade + excluded.quantidade
            """,
            (JOGADOR_ID, pacote_id, quantidade),
        )
        return atualizar_moedas(conn)


@app.get("/api/album")
def album():
    """Cartas do jogador (com os valores próprios dele) e pacotes fechados."""
    with get_connection() as conn:
        cartas = conn.execute(
            """
            SELECT c.id, c.nome, c.titulo, c.anime, c.tier,
                   c.dano_base, c.defesa_base, c.renda_base,
                   cj.copias, cj.elo, cj.dano, cj.defesa, cj.renda
            FROM carta_jogador cj JOIN carta c ON c.id = cj.carta_id
            WHERE cj.jogador_id = ?
            ORDER BY c.id
            """,
            (JOGADOR_ID,),
        ).fetchall()
        pacotes = conn.execute(
            """
            SELECT p.id, p.nome, pj.quantidade
            FROM pacote_jogador pj JOIN pacote p ON p.id = pj.pacote_id
            WHERE pj.jogador_id = ? AND pj.quantidade > 0
            """,
            (JOGADOR_ID,),
        ).fetchall()
        total = conn.execute("SELECT COUNT(*) FROM carta").fetchone()[0]
        # Um álbum por anime, com o nome do pacote daquele anime e o total de cartas
        albuns = conn.execute(
            """
            SELECT c.anime,
                   COALESCE((SELECT p.nome FROM pacote p WHERE p.anime = c.anime ORDER BY p.id LIMIT 1),
                            c.anime) AS nome,
                   COUNT(*) AS total
            FROM carta c
            GROUP BY c.anime
            ORDER BY MIN(c.id)
            """
        ).fetchall()
    return {
        "cartas": [montar_carta(c) for c in cartas],
        "pacotes": [dict(p) for p in pacotes],
        "albuns": [dict(a) for a in albuns],
        "total_cartas": total,
    }


@app.post("/api/pacotes/{pacote_id}/abrir")
def abrir_pacote(pacote_id: int, quantidade: int = Query(1, ge=1, le=MAX_POR_VEZ)):
    """Abre 1 ou mais pacotes. Cada um sorteia 1 carta usando os pesos de pacote_carta."""
    with get_connection() as conn:
        # soma a renda antes de a coleção mudar, para não contar as cartas novas no passado
        atualizar_moedas(conn)
        tenho = conn.execute(
            "SELECT quantidade FROM pacote_jogador WHERE jogador_id = ? AND pacote_id = ?",
            (JOGADOR_ID, pacote_id),
        ).fetchone()
        if not tenho or tenho["quantidade"] < quantidade:
            raise HTTPException(status_code=400, detail="Você não tem pacotes suficientes.")

        opcoes = conn.execute(
            "SELECT carta_id, peso FROM pacote_carta WHERE pacote_id = ?", (pacote_id,)
        ).fetchall()
        conn.execute(
            "UPDATE pacote_jogador SET quantidade = quantidade - ? WHERE jogador_id = ? AND pacote_id = ?",
            (quantidade, JOGADOR_ID, pacote_id),
        )

        resultados = []
        for _ in range(quantidade):
            carta_id = random.choices(
                [o["carta_id"] for o in opcoes], weights=[o["peso"] for o in opcoes], k=1
            )[0]
            resultado = adicionar_carta(conn, JOGADOR_ID, carta_id)
            carta = conn.execute(
                """
                SELECT c.id, c.nome, c.titulo, c.anime, c.tier,
                       c.dano_base, c.defesa_base, c.renda_base,
                       cj.copias, cj.elo, cj.dano, cj.defesa, cj.renda
                FROM carta_jogador cj JOIN carta c ON c.id = cj.carta_id
                WHERE cj.jogador_id = ? AND cj.carta_id = ?
                """,
                (JOGADOR_ID, carta_id),
            ).fetchone()
            resultados.append({"carta": montar_carta(carta), **resultado})
    return {"resultados": resultados}
