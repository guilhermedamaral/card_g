import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'

export default function Home() {
  const [jogador, setJogador] = useState(null)

  useEffect(() => {
    const carregar = () =>
      fetch('/api/jogador')
        .then((r) => (r.ok ? r.json() : null))
        .then(setJogador)
        .catch(() => setJogador(null))
    carregar()
    const timer = setInterval(carregar, 1000) // atualiza as moedas a cada segundo
    return () => clearInterval(timer)
  }, [])

  return (
    <main className="tela">
      <h1 className="titulo">Card G</h1>
      <p className="subtitulo">Colecione cartas, monte seu álbum.</p>

      {jogador ? (
        <p className="status">
          🪙 {jogador.moedas} moedas (+{jogador.renda_por_segundo}/s) · 📦 {jogador.pacotes} pacote(s)
        </p>
      ) : (
        <p className="status aviso">Backend desligado: rode o FastAPI para ver seus dados.</p>
      )}

      <nav className="indice">
        <Link to="/loja" className="botao">
          <span className="icone">🛒</span>
          LOJA
          <small>Comprar pacotes</small>
        </Link>
        <Link to="/album" className="botao">
          <span className="icone">📖</span>
          Álbum
          <small>Ver cartas e abrir pacotes</small>
        </Link>
      </nav>
    </main>
  )
}
