import Carta from './Carta.jsx'

// Janela para "observar" uma carta: mostra ela grande, o elo, as cópias
// e quanto falta para o próximo elo.
export default function ObservarCarta({ carta, aviso, acoes, onFechar }) {
  const faltam = carta.copias_proximo_elo ? carta.copias_proximo_elo - carta.copias : 0

  return (
    <div className="revelacao" onClick={onFechar}>
      {aviso && <p>{aviso}</p>}
      <div className="observar" onClick={(e) => e.stopPropagation()}>
        <Carta carta={carta} />
        <div className="observar-info">
          <h2>{carta.nome}</h2>
          <p className="observar-titulo">{carta.titulo}</p>
          <dl>
            <dt>Tier</dt>
            <dd>{carta.tier}</dd>
            <dt>Elo</dt>
            <dd>{carta.elo} (x{carta.multiplicador})</dd>
            <dt>Cópias</dt>
            <dd>{carta.copias}</dd>
            <dt>Próximo elo</dt>
            <dd>
              {carta.proximo_elo
                ? `${carta.proximo_elo} com ${carta.copias_proximo_elo} cópias (faltam ${faltam})`
                : 'Elo máximo'}
            </dd>
            <dt>Dano</dt>
            <dd>{carta.dano} (base {carta.dano_base})</dd>
            <dt>Defesa</dt>
            <dd>{carta.defesa} (base {carta.defesa_base})</dd>
            <dt>Renda</dt>
            <dd>{carta.renda}/s (base {carta.renda_base}/s)</dd>
          </dl>
        </div>
      </div>
      {acoes}
      <small>Clique fora para fechar</small>
    </div>
  )
}
