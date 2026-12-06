interface Account {
  id: number
  name: string
  type: string
  initial_balance: number | string
  balance: number | string
}

interface Props {
  accounts: Account[]
  deleteAccount: (id: number) => void
  totalBalance: number
}

export default function AccountList({
  accounts,
  deleteAccount,
  totalBalance
}: Props) {

  // A API manda valores Decimal como string: converter antes de formatar.
  const formatCurrency = (value: number | string) =>
    Number(value ?? 0).toLocaleString("pt-BR", {
      style: "currency",
      currency: "BRL"
    })

  const accountTypeLabel: Record<string, string> = {
    bank: "Banco",
    cash: "Dinheiro",
    credit_card: "Cartão de Crédito",
    savings: "Poupança"
  }

  return (

    <div className="card">

      <h3 style={{ marginBottom: 20 }}>
        Contas
      </h3>

      {accounts.map((account) => (

        <div
          key={account.id}
          className="account-row"
        >

          <div>

            <div className="account-name">
              {account.name}
            </div>

            <div className="account-type">
              {accountTypeLabel[account.type]}
            </div>

          </div>

          <div className="account-actions">

            <span className="balance">
              {formatCurrency(account.balance)}
            </span>

            <button
              className="delete-btn"
              onClick={() => deleteAccount(account.id)}
            >
              Excluir
            </button>

          </div>

        </div>

      ))}

      <div className="total-row">

        <span>Total</span>

        <strong>
          {formatCurrency(totalBalance)}
        </strong>

      </div>

    </div>

  )
}