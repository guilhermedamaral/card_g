import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import Carta from '../components/Carta.jsx'
import ObservarCarta from '../components/ObservarCarta.jsx'

export default function Album() {
  const [cartas, setCartas] = useState([])
  const [pacotes, setPacotes] = useState([])
  const [total, setTotal] = useState(0)
  const [revelacao, setRevelacao] = useState(null) // { pacoteId, resultados }
  const [erroRevelacao, setErroRevelacao] = useState('')
  const [ocupado, setOcupado] = useState(false)
  const [observando, setObservando] = useState(null)
  const [erro, setErro] = useState('')
  const [precos, setPrecos] = useState({}) // valor de cada pacote, pelo id
  const [albuns, setAlbuns] = useState([])
  const [albumAtual, setAlbumAtual] = useState(null) // anime do álbum mostrado
  const [pacoteEscolhido, setPacoteEscolhido] = useState('')

  async function carregar() {
    try {
      const a = await fetch('/api/album').then((r) => r.json())
      setCartas(a.cartas)
      setPacotes(a.pacotes)
      setTotal(a.total_cartas)
      setAlbuns(a.albuns)
      setAlbumAtual((atual) => atual ?? a.albuns[0]?.anime ?? null)
      // mantém o pacote escolhido se ainda houver dele; senão escolhe o primeiro
      setPacoteEscolhido((atual) =>
        a.pacotes.some((p) => String(p.id) === String(atual)) ? atual : String(a.pacotes[0]?.id ?? '')
      )
    } catch {
      setErro('Não consegui falar com o backend. Ele está rodando?')
    }
  }

  useEffect(() => {
    carregar()
    fetch('/api/loja')
      .then((r) => r.json())
      .then((lista) => setPrecos(Object.fromEntries(lista.map((p) => [p.id, p.valor]))))
      .catch(() => {})
  }, [])

  async function abrirPacote(pacoteId, quantidade) {
    setErro('')
    setErroRevelacao('')
    const r = await fetch(`/api/pacotes/${pacoteId}/abrir?quantidade=${quantidade}`, { method: 'POST' })
    const dados = await r.json()
    if (!r.ok) {
      setErro(dados.detail)
      return
    }
    setRevelacao({ pacoteId, resultados: dados.resultados })
    carregar()
  }

  // Compra e já abre mais pacotes, direto da tela de cartas ganhas
  async function comprarEAbrir(quantidade) {
    if (ocupado) return
    setOcupado(true)
    setErroRevelacao('')
    try {
      const r = await fetch(`/api/loja/comprar/${revelacao.pacoteId}?quantidade=${quantidade}`, {
        method: 'POST',
      })
      if (!r.ok) {
        setErroRevelacao((await r.json()).detail)
        return
      }
      await abrirPacote(revelacao.pacoteId, quantidade)
    } finally {
      setOcupado(false)
    }
  }

  function fecharRevelacao() {
    setRevelacao(null)
    setErroRevelacao('')
  }

  // Barra com "Mais 1" e "Mais 10"; o clique não fecha a tela
  const preco = revelacao ? precos[revelacao.pacoteId] ?? '?' : 0
  const acoesRevelacao = revelacao && (
    <div className="acoes-revelacao" onClick={(e) => e.stopPropagation()}>
      <div className="botoes">
        <button className="botao-acao" onClick={() => comprarEAbrir(1)} disabled={ocupado}>
          Mais 1 ({preco} 🪙)
        </button>
        <button className="botao-acao" onClick={() => comprarEAbrir(10)} disabled={ocupado}>
          Mais 10 ({preco === '?' ? '?' : preco * 10} 🪙)
        </button>
      </div>
      {erroRevelacao && <p className="status aviso">{erroRevelacao}</p>}
    </div>
  )

  const qtdEscolhido = pacotes.find((p) => String(p.id) === String(pacoteEscolhido))?.quantidade ?? 0
  const cartasDoAlbum = cartas.filter((c) => c.anime === albumAtual)

  // Vai para o álbum anterior (-1) ou próximo (+1); do último volta para o primeiro
  function mudarAlbum(passo) {
    if (albuns.length === 0) return
    const i = albuns.findIndex((a) => a.anime === albumAtual)
    const novo = (i + passo + albuns.length) % albuns.length
    setAlbumAtual(albuns[novo].anime)
  }

  function textoRevelacao(d) {
    if (d.nova) return 'Carta nova!'
    if (d.subiu_elo) return `Cópia! Sua carta subiu para o elo ${d.carta.elo}`
    return `Cópia! Agora você tem ${d.carta.copias}`
  }

  function textoCurto(d) {
    if (d.nova) return 'Nova!'
    if (d.subiu_elo) return `Subiu para ${d.carta.elo}!`
    return `Cópia (${d.carta.copias})`
  }

  return (
    <main className="tela album">
      <h1 className="titulo">Álbum</h1>
      <p className="subtitulo">{cartas.length} de {total} cartas · clique numa carta para observar</p>

      <section className="pacotes-fechados">
        {pacotes.length === 0 ? (
          <p className="status aviso">
            Nenhum pacote fechado. <Link to="/loja" className="voltar">Comprar na LOJA</Link>
          </p>
        ) : (
          <div className="pacote-fechado">
            <select
              className="seletor"
              value={pacoteEscolhido}
              onChange={(e) => setPacoteEscolhido(e.target.value)}
            >
              {pacotes.map((p) => (
                <option key={p.id} value={p.id}>
                  📦 {p.nome} ({p.quantidade})
                </option>
              ))}
            </select>
            <div className="botoes">
              <button className="botao-acao" onClick={() => abrirPacote(Number(pacoteEscolhido), 1)}>
                Abrir 1
              </button>
              <button
                className="botao-acao"
                onClick={() => abrirPacote(Number(pacoteEscolhido), 10)}
                disabled={qtdEscolhido < 10}
                title={qtdEscolhido < 10 ? 'Precisa de 10 pacotes' : ''}
              >
                Abrir 10
              </button>
            </div>
          </div>
        )}
      </section>
      {erro && <p className="status aviso">{erro}</p>}

      {revelacao && revelacao.resultados.length === 1 && (
        <ObservarCarta
          key={revelacao.resultados[0].carta.copias + '-' + revelacao.resultados[0].carta.id}
          carta={revelacao.resultados[0].carta}
          aviso={textoRevelacao(revelacao.resultados[0])}
          acoes={acoesRevelacao}
          onFechar={fecharRevelacao}
        />
      )}

      {revelacao && revelacao.resultados.length > 1 && (
        <div className="revelacao" onClick={fecharRevelacao}>
          <p>Você abriu {revelacao.resultados.length} pacotes!</p>
          <div className="grade-cartas resultado-multiplo">
            {revelacao.resultados.map((d, i) => (
              <div key={i} className="resultado-item">
                <Carta carta={d.carta} />
                <span className="resultado-texto">{textoCurto(d)}</span>
              </div>
            ))}
          </div>
          {acoesRevelacao}
          <small>Clique fora para fechar</small>
        </div>
      )}

      {observando && <ObservarCarta carta={observando} onFechar={() => setObservando(null)} />}

      <nav className="navegar-album">
        <button className="botao-seta" onClick={() => mudarAlbum(-1)} title="Álbum anterior">
          {'<<'}
        </button>
        <select className="seletor" value={albumAtual ?? ''} onChange={(e) => setAlbumAtual(e.target.value)}>
          {albuns.map((a) => (
            <option key={a.anime} value={a.anime}>
              {a.nome} ({cartas.filter((c) => c.anime === a.anime).length}/{a.total})
            </option>
          ))}
        </select>
        <button className="botao-seta" onClick={() => mudarAlbum(1)} title="Próximo álbum">
          {'>>'}
        </button>
      </nav>

      <section className="grade-cartas">
        {cartasDoAlbum.length === 0 && (
          <p className="status aviso">Nenhuma carta deste álbum ainda. Abra um pacote!</p>
        )}
        {cartasDoAlbum.map((c) => (
          <Carta key={c.id} carta={c} onClick={() => setObservando(c)} />
        ))}
      </section>

      <Link to="/" className="voltar">← Voltar ao índice</Link>
    </main>
  )
}
