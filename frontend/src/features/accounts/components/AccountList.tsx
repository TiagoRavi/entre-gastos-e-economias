import { formatBRL, isNegative } from "../../../shared/utils/money"
import { accountTypeInfo } from "../types"
import type { Account } from "../types"

interface Props {
  accounts: Account[]
  loading: boolean
  onEdit: (account: Account) => void
  onDelete: (account: Account) => void
}

export default function AccountList({ accounts, loading, onEdit, onDelete }: Props) {
  return (
    <section className="card account-list" aria-label="Contas ativas">
      <h3>Suas contas</h3>

      {loading && <p className="accounts-hint">Carregando…</p>}
      {!loading && accounts.length === 0 && (
        <p className="accounts-hint">Nenhuma conta ainda. Crie a primeira no formulário.</p>
      )}

      <ul>
        {accounts.map((account) => {
          const info = accountTypeInfo(account.type)
          return (
            <li key={account.id} className="account-item">
              <span className="account-icon" aria-hidden="true">{info.icon}</span>

              <div className="account-info">
                <span className="account-item-name">{account.name}</span>
                <span className="accounts-hint">{info.label}</span>
              </div>

              <strong className={`account-balance${isNegative(account.balance) ? " is-negative" : ""}`}>
                {formatBRL(account.balance)}
              </strong>

              <div className="account-item-actions">
                <button type="button" className="link-action" onClick={() => onEdit(account)}
                  aria-label={`Editar ${account.name}`}>
                  Editar
                </button>
                <button type="button" className="link-danger" onClick={() => onDelete(account)}
                  aria-label={`Excluir ${account.name}`}>
                  Excluir
                </button>
              </div>
            </li>
          )
        })}
      </ul>
    </section>
  )
}
