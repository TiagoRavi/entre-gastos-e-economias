import { Link } from "react-router-dom"
import { useAuth } from "../context/useAuth"
import Footer from "../shared/components/navigation/Footer"
import Topbar from "../shared/components/navigation/Topbar"
import "./landing.css"

const FEATURES = [
  { icon: "🏦", title: "Contas", text: "Banco, carteira, cartão e poupança, com o saldo de cada uma e o total." },
  { icon: "💸", title: "Transações e transferências", text: "Receitas e despesas por conta e categoria; transferências não contam como gasto." },
  { icon: "🏷️", title: "Categorias", text: "Separe receitas e despesas do seu jeito e corrija nomes quando quiser." },
  { icon: "🎯", title: "Orçamentos", text: "Um limite por categoria no mês. O que sobra vira economia quando o mês fecha." },
  { icon: "📊", title: "Painel por período", text: "Veja um mês, um intervalo de meses ou tudo desde o início." },
  { icon: "💬", title: "Assistente", text: "Pergunte sobre seus gastos e receba respostas com base nos seus números." }
]

// Valores de exemplo, só para ilustrar (não vêm da API).
const PREVIEW_BARS = [
  { name: "Moradia", value: "R$ 1.500,00", width: "56%" },
  { name: "Mercado", value: "R$ 800,00", width: "30%" },
  { name: "Transporte", value: "R$ 400,00", width: "14%" }
]

function DashboardPreview() {
  return (
    <figure className="landing-preview" aria-label="Ilustração do painel com valores de exemplo">
      <span className="landing-preview-tag">Ilustração</span>
      <div className="landing-preview-tiles">
        <div>
          <span>Receitas</span>
          <strong className="is-income">R$ 5.000,00</strong>
        </div>
        <div>
          <span>Despesas</span>
          <strong className="is-expense">R$ 2.700,00</strong>
        </div>
        <div>
          <span>Economia do mês</span>
          <strong>R$ 2.300,00</strong>
        </div>
      </div>
      <div className="landing-preview-card">
        <p>Para onde foi o dinheiro</p>
        <ul>
          {PREVIEW_BARS.map((bar) => (
            <li key={bar.name}>
              <div className="landing-preview-row">
                <span>{bar.name}</span>
                <span>{bar.value}</span>
              </div>
              <div className="landing-preview-track">
                <div style={{ width: bar.width }} />
              </div>
            </li>
          ))}
        </ul>
      </div>
    </figure>
  )
}

export default function Landing() {
  const { isAuthenticated } = useAuth()

  const actions = isAuthenticated ? (
    <Link to="/dashboard" className="landing-btn is-primary">Ir para o painel</Link>
  ) : (
    <>
      <Link to="/register" className="landing-btn is-primary">Começar agora</Link>
      <Link to="/login" className="landing-btn">Já tenho conta</Link>
    </>
  )

  return (
    <div className="landing">
      <Topbar />

      <main>
        <section className="landing-hero">
          <div className="landing-hero-text">
            <h1>Controle total das suas finanças</h1>
            <p>
              Contas, transações, orçamentos e economia do mês em um só lugar,
              com números que fecham.
            </p>
            <div className="landing-actions">{actions}</div>
          </div>
          <DashboardPreview />
        </section>

        <section className="landing-features" aria-labelledby="landing-features-title">
          <h2 id="landing-features-title">O que você pode fazer</h2>
          <ul className="landing-feature-grid">
            {FEATURES.map((f) => (
              <li key={f.title} className="landing-feature">
                <span className="landing-feature-icon" aria-hidden="true">{f.icon}</span>
                <h3>{f.title}</h3>
                <p>{f.text}</p>
              </li>
            ))}
          </ul>
        </section>

        <section className="landing-cta">
          <h2>{isAuthenticated ? "Seu painel está pronto" : "Comece a organizar hoje"}</h2>
          <p>
            {isAuthenticated
              ? "Veja como está o seu mês."
              : "Crie sua conta em menos de um minuto."}
          </p>
          <div className="landing-actions">{actions}</div>
        </section>
      </main>

      <Footer />
    </div>
  )
}
