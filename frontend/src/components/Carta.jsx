import './Carta.css'

// Classe CSS a partir do tier: "Super Rara" -> "tier-super-rara"
function classeTier(tier) {
  return 'tier-' + tier.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/ /g, '-')
}

// Layout da carta:
// - canto superior esquerdo: tier (fixo da carta)
// - canto superior direito: dano e defesa
// - meio: espaço da arte (vazio por enquanto) e o elo da sua carta
// - faixa de baixo: nome, título e renda por segundo
export default function Carta({ carta, onClick }) {
  return (
    <div
      className={`carta ${classeTier(carta.tier)} ${onClick ? 'clicavel' : ''}`}
      onClick={onClick}
      title={carta.tier}
    >
      <div className="carta-topo">
        <div className="selo selo-tier">
          <span className="rotulo">TIER</span>
          <span className="valor">{carta.tier_sigla}</span>
        </div>
        <div className="selos-direita">
          <div className="selo">
            <span className="rotulo">DAN</span>
            <span className="valor">{carta.dano}</span>
          </div>
          <div className="selo">
            <span className="rotulo">DEF</span>
            <span className="valor">{carta.defesa}</span>
          </div>
        </div>
      </div>

      <div className="carta-arte">
        {carta.imagem && <img src={carta.imagem} alt={carta.nome} />}
        <span className={`elo elo-${carta.elo.toLowerCase()}`}>{carta.elo}</span>
      </div>

      <div className="carta-rodape">
        <div className="carta-nome">{carta.nome}</div>
        <div className="carta-linha">
          <span className="carta-titulo">{carta.titulo}</span>
          <span className="carta-renda">🪙 {carta.renda}/s</span>
        </div>
      </div>

      {carta.copias > 1 && <div className="carta-qtd">x{carta.copias}</div>}
    </div>
  )
}
