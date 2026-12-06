import { formatBRL } from "../../../shared/utils/money"
import { accountTypeInfo } from "../types"
import type { Account } from "../types"

interface Props {
  accounts: Account[]
  onUnarchive: (account: Account) => void
}

// Contas excluídas que tinham transações: o histórico fica, e dá para reativar.
export default function ArchivedAccounts({ accounts, onUnarchive }: Props) {
  if (accounts.length === 0) return null

  return (
    <details className="card archived-accounts">
      <summary>
        Contas arquivadas <span className="archived-count">{accounts.length}</span>
      </summary>

      <p className="accounts-hint">
        Foram excluídas quando já tinham transações. O histórico continua nos relatórios;
        reative para voltar a usá-las.
      </p>

      <ul>
        {accounts.map((account) => {
          const info = accountTypeInfo(account.type)
          return (
            <li key={account.id} className="account-item is-archived">
              <span className="account-icon" aria-hidden="true">{info.icon}</span>
              <div className="account-info">
                <span className="account-item-name">{account.name}</span>
                <span className="accounts-hint">{info.label}</span>
              </div>
              <span className="account-balance">{formatBRL(account.balance)}</span>
              <div className="account-item-actions">
                <button type="button" className="link-action" onClick={() => onUnarchive(account)}
                  aria-label={`Reativar ${account.name}`}>
                  Reativar
                </button>
              </div>
            </li>
          )
        })}
      </ul>
    </details>
  )
}
