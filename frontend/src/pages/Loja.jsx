import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'

export default function Loja() {
  const [jogador, setJogador] = useState(null)
  const [pacotes, setPacotes] = useState([])
  const [mensagem, setMensagem] = useState('')

  async function carregarJogador() {
    try {
      const r = await fetch('/api/jogador')
      setJogador(await r.json())
    } catch {
      setMensagem('Não consegui falar com o backend. Ele está rodando?')
    }
  }

  useEffect(() => {
    fetch('/api/loja')
      .then((r) => r.json())
      .then(setPacotes)
      .catch(() => {})
    carregarJogador()
    const timer = setInterval(carregarJogador, 1000) // atualiza as moedas a cada segundo
    return () => clearInterval(timer)
  }, [])

  async function comprar(pacote, quantidade) {
    const r = await fetch(`/api/loja/comprar/${pacote.id}?quantidade=${quantidade}`, { method: 'POST' })
    const dados = await r.json()
    if (!r.ok) {
      setMensagem(dados.detail)
      return
    }
    setJogador(dados)
    setMensagem(`${quantidade}x ${pacote.nome} comprado! Abra no Álbum.`)
  }

  return (
    <main className="tela">
      <h1 className="titulo">LOJA</h1>
      {jogador && (
        <p className="subtitulo">
          🪙 {jogador.moedas} moedas (+{jogador.renda_por_segundo}/s) · 📦 {jogador.pacotes} pacote(s)
        </p>
      )}

      <div className="indice">
        {pacotes.map((p) => (
          <div key={p.id} className="produto">
            <span className="icone">📦</span>
            <strong>{p.nome}</strong>
            <small>1 carta aleatória</small>
            <div className="botoes">
              <button
                className="botao-acao"
                onClick={() => comprar(p, 1)}
                disabled={!jogador || jogador.moedas < p.valor}
              >
                1 por {p.valor} 🪙
              </button>
              <button
                className="botao-acao"
                onClick={() => comprar(p, 10)}
                disabled={!jogador || jogador.moedas < p.valor * 10}
              >
                10 por {p.valor * 10} 🪙
              </button>
            </div>
          </div>
        ))}
      </div>

      {mensagem && <p className="status aviso">{mensagem}</p>}
      {jogador && jogador.renda_por_segundo === 0 && (
        <p className="status aviso">Suas cartas geram moedas. Abra seu pacote no Álbum para começar a ganhar.</p>
      )}

      <div className="links">
        <Link to="/album" className="voltar">Ir para o Álbum</Link>
        <Link to="/" className="voltar">← Voltar ao índice</Link>
      </div>
    </main>
  )
}
