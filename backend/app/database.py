import math
import sqlite3
import time
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "card_g.db"
VERSAO_BANCO = 3

# Tier: fixo da carta, só mostra o quão rara ela é. Sigla aparece na carta.
TIERS = {
    "Comum": "C",
    "Incomum": "I",
    "Rara": "R",
    "Super Rara": "SR",
    "Lendária": "L",
    "Evento": "EV",
}

# Elo: sobe com as cópias que o jogador tem e multiplica dano, defesa e renda.
# (nome, cópias mínimas, multiplicador)
ELOS = [
    ("Normal", 1, 1.0),
    ("Bronze", 2, 1.25),
    ("Prata", 10, 1.5),
    ("Ouro", 50, 2.0),
    ("Platina", 100, 3.0),
    ("Diamante", 1000, 5.0),
]

# Valores base das cartas, iguais para todos os jogadores.
# (id, nome, titulo, anime, tier, dano_base, defesa_base, renda_base)
CARTAS = [
    (1, "Kaito Renjiro", "Espadachim Errante", "original", "Comum", 2, 3, 1),
    (2, "Mirei Hoshizora", "Maga das Estrelas", "original", "Incomum", 3, 2, 2),
    (3, "Gonta Ishibashi", "Guardião de Pedra", "original", "Rara", 1, 6, 3),
    (4, "Sayuri Kagenami", "Ninja das Sombras", "original", "Super Rara", 5, 3, 5),
    (5, "Ryuen Tenkai", "Dragão Celestial", "original", "Lendária", 8, 7, 12),
    # Pacote Naruto
    (6, "Konohamaru Sarutobi", "Aprendiz da Folha", "naruto", "Comum", 2, 2, 1),
    (7, "Sakura Haruno", "Ninja Médica", "naruto", "Incomum", 3, 4, 2),
    (8, "Kakashi Hatake", "Ninja Copiador", "naruto", "Rara", 5, 4, 4),
    (9, "Sasuke Uchiha", "Vingador", "naruto", "Super Rara", 7, 4, 6),
    (10, "Naruto Uzumaki", "Ninja da Folha", "naruto", "Lendária", 9, 6, 12),
]

# Imagem de cada carta (arquivo em frontend/public/cartas/). Carta sem imagem
# mostra só o fundo da cor do tier.
IMAGENS = {
    6: "/cartas/konohamaru.svg",
    7: "/cartas/sakura.svg",
}

# (id, nome, anime, valor, raridade_base)
PACOTES = [
    (1, "Pacote Inicial", "original", 1, 1),
    (2, "Naruto", "naruto", 1, 1),
]

# Quais cartas cada pacote pode dar, e a chance (peso) de cada uma.
# (pacote_id, carta_id, peso)
PACOTE_CARTAS = [
    (1, 1, 50),  # Comum
    (1, 2, 25),  # Incomum
    (1, 3, 15),  # Rara
    (1, 4, 7),   # Super Rara
    (1, 5, 3),   # Lendária
    (2, 6, 50),  # Comum
    (2, 7, 25),  # Incomum
    (2, 8, 15),  # Rara
    (2, 9, 7),   # Super Rara
    (2, 10, 3),  # Lendária
]


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def elo_por_copias(copias: int) -> dict:
    """Elo atual e o próximo (com quantas cópias faltam)."""
    atual = ELOS[0]
    proximo = None
    for elo in ELOS:
        if copias >= elo[1]:
            atual = elo
        elif proximo is None:
            proximo = elo
    return {
        "elo": atual[0],
        "multiplicador": atual[2],
        "proximo_elo": proximo[0] if proximo else None,
        "copias_proximo_elo": proximo[1] if proximo else None,
    }


def valores_da_carta(carta, copias: int) -> dict:
    e = elo_por_copias(copias)
    m = e["multiplicador"]
    # arredonda para cima, para todo elo novo melhorar a carta
    return {
        "elo": e["elo"],
        "dano": math.ceil(carta["dano_base"] * m),
        "defesa": math.ceil(carta["defesa_base"] * m),
        "renda": math.ceil(carta["renda_base"] * m),
    }


def _criar_tabelas(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS jogador (
            id INTEGER PRIMARY KEY,
            moedas INTEGER NOT NULL DEFAULT 0,
            ultima_coleta REAL NOT NULL
        );

        -- Valores base, iguais para todos. tier é fixo.
        CREATE TABLE IF NOT EXISTS carta (
            id INTEGER PRIMARY KEY,
            nome TEXT NOT NULL,
            titulo TEXT NOT NULL,
            anime TEXT NOT NULL,
            tier TEXT NOT NULL,
            dano_base INTEGER NOT NULL,
            defesa_base INTEGER NOT NULL,
            renda_base INTEGER NOT NULL
        );

        CREATE TABLE IF NOT EXISTS pacote (
            id INTEGER PRIMARY KEY,
            nome TEXT NOT NULL,
            anime TEXT NOT NULL,
            valor INTEGER NOT NULL,
            raridade_base INTEGER NOT NULL
        );

        -- Uma carta pode sair de vários pacotes; peso = chance relativa
        CREATE TABLE IF NOT EXISTS pacote_carta (
            pacote_id INTEGER NOT NULL REFERENCES pacote(id),
            carta_id INTEGER NOT NULL REFERENCES carta(id),
            peso INTEGER NOT NULL,
            PRIMARY KEY (pacote_id, carta_id)
        );

        -- A carta de cada jogador: cópias, elo e valores próprios
        CREATE TABLE IF NOT EXISTS carta_jogador (
            jogador_id INTEGER NOT NULL REFERENCES jogador(id),
            carta_id INTEGER NOT NULL REFERENCES carta(id),
            copias INTEGER NOT NULL DEFAULT 1,
            elo TEXT NOT NULL,
            dano INTEGER NOT NULL,
            defesa INTEGER NOT NULL,
            renda INTEGER NOT NULL,
            PRIMARY KEY (jogador_id, carta_id)
        );

        -- Pacotes fechados que o jogador tem
        CREATE TABLE IF NOT EXISTS pacote_jogador (
            jogador_id INTEGER NOT NULL REFERENCES jogador(id),
            pacote_id INTEGER NOT NULL REFERENCES pacote(id),
            quantidade INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY (jogador_id, pacote_id)
        );
        """
    )


def _semear(conn: sqlite3.Connection) -> None:
    conn.executemany("INSERT OR REPLACE INTO carta VALUES (?, ?, ?, ?, ?, ?, ?, ?)", CARTAS)
    conn.executemany("INSERT OR REPLACE INTO pacote VALUES (?, ?, ?, ?, ?)", PACOTES)
    conn.execute("DELETE FROM pacote_carta")
    conn.executemany("INSERT INTO pacote_carta VALUES (?, ?, ?)", PACOTE_CARTAS)


def _migrar_da_versao_2(conn: sqlite3.Connection) -> None:
    """Versão 2 usava raridade numérica. Troca por tier/elo mantendo as cópias do jogador."""
    minhas = conn.execute("SELECT jogador_id, carta_id, copias FROM carta_jogador").fetchall()
    conn.executescript("DROP TABLE carta_jogador; DROP TABLE pacote_carta; DROP TABLE carta;")
    _criar_tabelas(conn)
    _semear(conn)
    for m in minhas:
        _gravar_carta_jogador(conn, m["jogador_id"], m["carta_id"], m["copias"])


def _gravar_carta_jogador(conn, jogador_id: int, carta_id: int, copias: int) -> None:
    base = conn.execute("SELECT * FROM carta WHERE id = ?", (carta_id,)).fetchone()
    v = valores_da_carta(base, copias)
    conn.execute(
        """
        INSERT INTO carta_jogador VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT (jogador_id, carta_id) DO UPDATE SET
            copias = excluded.copias, elo = excluded.elo, dano = excluded.dano,
            defesa = excluded.defesa, renda = excluded.renda
        """,
        (jogador_id, carta_id, copias, v["elo"], v["dano"], v["defesa"], v["renda"]),
    )


def adicionar_carta(conn: sqlite3.Connection, jogador_id: int, carta_id: int) -> dict:
    """Dá uma carta ao jogador. Cópias repetidas podem subir o elo da carta dele."""
    minha = conn.execute(
        "SELECT copias, elo FROM carta_jogador WHERE jogador_id = ? AND carta_id = ?",
        (jogador_id, carta_id),
    ).fetchone()
    copias = (minha["copias"] if minha else 0) + 1
    _gravar_carta_jogador(conn, jogador_id, carta_id, copias)
    novo_elo = elo_por_copias(copias)["elo"]
    return {
        "nova": minha is None,
        "subiu_elo": minha is not None and novo_elo != minha["elo"],
    }


def init_db() -> None:
    with get_connection() as conn:
        versao = conn.execute("PRAGMA user_version").fetchone()[0]
        if versao == 2:
            conn.execute("PRAGMA foreign_keys = OFF")
            _migrar_da_versao_2(conn)
            conn.execute("PRAGMA foreign_keys = ON")
        else:
            _criar_tabelas(conn)
            _semear(conn)

        if not conn.execute("SELECT 1 FROM jogador WHERE id = 1").fetchone():
            # Jogador novo começa com 1 pacote
            conn.execute(
                "INSERT INTO jogador (id, moedas, ultima_coleta) VALUES (1, 0, ?)", (time.time(),)
            )
            conn.execute("INSERT INTO pacote_jogador VALUES (1, 1, 1)")

        if versao != VERSAO_BANCO:
            conn.execute(f"PRAGMA user_version = {VERSAO_BANCO}")
