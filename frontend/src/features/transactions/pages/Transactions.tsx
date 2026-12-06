import { useEffect, useState } from "react"
import { api } from "../../../api/client"
import { todayLocal } from "../../../shared/utils/date"

type Account = {
  id: number
  name: string
}

type Category = {
  id: number
  name: string
}

type TransactionStatus = "pending" | "confirmed"

type Transaction = {
  id: number
  account_id: number
  category_id: number | null
  type: "income" | "expense"
  amount: number | string
  description: string | null
  date: string
  status: TransactionStatus
  transfer_id?: string | null
  category?: Category
}

type TransactionFilters = {
  page: number
  limit: number
  status: string
  type: string
  categoryId: string
  startDate: string  // AAAA-MM-DD, inclusivo ("" = sem limite)
  endDate: string    // AAAA-MM-DD, inclusivo ("" = sem limite)
}

const fetchTransactions = async (f: TransactionFilters) => {
  const res = await api.get("/transactions/", {
    params: {
      page: f.page,
      limit: f.limit,
      status: f.status || undefined,
      transaction_type: f.type || undefined,
      category_id: f.categoryId ? Number(f.categoryId) : undefined,
      start_date: f.startDate || undefined,
      end_date: f.endDate || undefined
    }
  })
  return {
    items: (res.data.items || []) as Transaction[],
    pages: (res.data.pages || 1) as number
  }
}

// ESTADO:
export default function Transactions() {

  const [editingTransaction, setEditingTransaction] =
  useState<Transaction | null>(null)

  const today = todayLocal()

  const [transactions, setTransactions] = useState<Transaction[]>([])
  const [accounts, setAccounts] = useState<Account[]>([])
  const [categories, setCategories] = useState<Category[]>([])

  const [accountId, setAccountId] = useState("")
  const [categoryId, setCategoryId] = useState("")
  const [type, setType] = useState<"income" | "expense">("expense")
  const [amount, setAmount] = useState("")
  const [description, setDescription] = useState("")
  const [date, setDate] = useState(today)

  const [openModal, setOpenModal] = useState(false)
  const [openMenuId, setOpenMenuId] = useState<number | null>(null)

  const [page, setPage] = useState(1)
  const [limit, setLimit] = useState(10)
  const [totalPages, setTotalPages] = useState(1)
  const [filterStatus, setFilterStatus] = useState("")
  const [filterType, setFilterType] = useState("")
  const [filterCategoryId, setFilterCategoryId] = useState("")
  const [filterStartDate, setFilterStartDate] = useState("")
  const [filterEndDate, setFilterEndDate] = useState("")
  const [openTransferModal, setOpenTransferModal] = useState(false)
  
  const [transferFrom, setTransferFrom] = useState("")
  const [transferTo, setTransferTo] = useState("")
  const [transferAmount, setTransferAmount] = useState("")
  const [transferDate, setTransferDate] = useState(today)
  const [transferDescription, setTransferDescription] = useState("")

  const toggleMenu = (id: number) => {
    setOpenMenuId(prev => prev === id ? null : id)
  }

  const applyTransactions = (data: { items: Transaction[], pages: number }) => {
    setTransactions(data.items)
    setTotalPages(data.pages)
  }

  // Recarrega após criar/editar/excluir, com os filtros atuais.
  const loadTransactions = async () => {

    try {

      applyTransactions(await fetchTransactions({
        page,
        limit,
        status: filterStatus,
        type: filterType,
        categoryId: filterCategoryId,
        startDate: filterStartDate,
        endDate: filterEndDate
      }))

    } catch (error) {
      console.error("Erro ao carregar transações", error)
    }

  }

  // Contas e categorias: só na montagem. O estado é aplicado no callback
  // da promise, não de forma síncrona no efeito (regra do React Compiler).
  useEffect(() => {
    Promise.all([
      api.get("/accounts/"),
      api.get("/categories/")
    ])
      .then(([accountsRes, categoriesRes]) => {
        setAccounts(accountsRes.data)
        setCategories(categoriesRes.data)
      })
      .catch((error) => console.error("Erro ao carregar dados", error))
  }, [])

  // Transações: na montagem e sempre que a página ou um filtro muda.
  useEffect(() => {
    fetchTransactions({
      page,
      limit,
      status: filterStatus,
      type: filterType,
      categoryId: filterCategoryId,
      startDate: filterStartDate,
      endDate: filterEndDate
    })
      .then(applyTransactions)
      .catch((error) => console.error("Erro ao carregar transações", error))
  }, [
    page,
    limit,
    filterStatus,
    filterType,
    filterCategoryId,
    filterStartDate,
    filterEndDate
  ])

  const resetForm = () => {
    setAccountId("")
    setCategoryId("")
    setType("expense")
    setAmount("")
    setDescription("")
    setDate(today)
  }

  const editTransaction = (transaction: Transaction) => {
    setEditingTransaction(transaction)

    setAccountId(String(transaction.account_id))

    setCategoryId(
      transaction.category_id
        ? String(transaction.category_id)
        : ""
    )

    setType(transaction.type)

    setAmount(
      Math.abs(Number(transaction.amount)).toLocaleString("pt-BR", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
      })
    )

    setDescription(transaction.description || "")
    setDate(transaction.date)

    setOpenMenuId(null)
    setOpenModal(true)
  }

  const getCategoryName = (categoryId: number | null) => {

    if (!categoryId) return "Sem categoria"

    const category = categories.find(c => c.id === categoryId)
    return category ? category.name : "Sem categoria"

  }

  const createTransaction = async () => {

    if (!accountId || !amount) return

    try {

      let value = Number(
        amount
          .replace(/\./g, "")
          .replace(",", ".")
      )

      value = type === "expense"
        ? -Math.abs(value)
        : Math.abs(value)

      await api.post("/transactions/", {
        account_id: Number(accountId),
        category_id: categoryId ? Number(categoryId) : null,
        type,
        amount: value,
        description,
        status: "pending",
        date
      })

      resetForm()
      await loadTransactions()
      setOpenModal(false)

    } catch (error) {
      console.error("Erro ao criar transação", error)
    }

  }

  const updateTransaction = async () => {
    if (!editingTransaction || !accountId || !amount) {
      alert("Preencha os campos obrigatórios.")
      return
    }

    try {
      const parsedAmount = Number(
        amount
          .replace(/\./g, "")
          .replace(",", ".")
      )

      if (!Number.isFinite(parsedAmount) || parsedAmount <= 0) {
        alert("Informe um valor válido.")
        return
      }

      const value =
        type === "expense"
          ? -Math.abs(parsedAmount)
          : Math.abs(parsedAmount)

      await api.put(`/transactions/${editingTransaction.id}`, {
        account_id: Number(accountId),
        category_id: categoryId ? Number(categoryId) : null,
        type,
        amount: value,
        description,
        date
      })

      resetForm()
      setEditingTransaction(null)

      await loadTransactions()

      setOpenModal(false)

    } catch (error) {
      console.error("Erro ao atualizar transação:", error)
      alert("Não foi possível atualizar a transação.")
    }
  }

  const createTransfer = async () => {

  if (!transferFrom || !transferTo || !transferAmount) return

  if (transferFrom === transferTo) {
    alert("Conta origem e destino não podem ser iguais")
    return
  }

  try {

    await api.post("/transfers/", {
      from_account_id: Number(transferFrom),
      to_account_id: Number(transferTo),
      amount: Number(
        transferAmount
          .replace(/\./g, "")
          .replace(",", ".")
      ),
      description: transferDescription,
      date: transferDate
    })

    setTransferFrom("")
    setTransferTo("")
    setTransferAmount("")
    setTransferDescription("")
    setTransferDate(today)

    await loadTransactions()

    setOpenTransferModal(false)

  } catch (error) {
    console.error("Erro ao transferir", error)
  }

}

  const deleteTransaction = async (id: number) => {

    if (!confirm("Deseja excluir esta transação? (Se for uma transferência, as duas pontas serão excluídas.)")) return

    try {

      await api.delete(`/transactions/${id}`)
      await loadTransactions()

    } catch (error) {
      console.error("Erro ao excluir transação", error)
    }

  }

  const confirmTransaction = async (id: number) => {

    try {

      await api.patch(`/transactions/${id}/confirm`)
      await loadTransactions()

    } catch (error) {
      console.error("Erro ao confirmar transação", error)
    }

  }

  const formatCurrency = (value: number | string | null | undefined) =>
  Number(value ?? 0).toLocaleString("pt-BR", {
    style: "currency",
    currency: "BRL",
    minimumFractionDigits: 2,
    maximumFractionDigits: 2
  })

  const menuItem: React.CSSProperties = {
    padding: "10px 12px",
    border: "none",
    background: "transparent",
    textAlign: "left",
    cursor: "pointer",
    fontSize: "14px"
  }

  const getStatusBadge = (status: TransactionStatus) => {

    if (status === "confirmed") {
      return (
        <span style={{
          background: "#dcfce7",
          color: "#166534",
          padding: "4px 8px",
          borderRadius: "6px",
          fontSize: "12px",
          fontWeight: 500
        }}>
          Confirmado
        </span>
      )
    }

    return (
      <span style={{
        background: "#fef9c3",
        color: "#92400e",
        padding: "4px 8px",
        borderRadius: "6px",
        fontSize: "12px",
        fontWeight: 500
      }}>
        Pendente
      </span>
    )
  }

  return (

    <div onClick={() => setOpenMenuId(null)}>

      {/* HEADER */}

      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          marginBottom: "20px"
        }}
      >
        <h1>Transações</h1>

<div style={{ display: "flex", gap: "10px" }}>

  <button
    className="button-secondary"
    onClick={(e) => {
      e.stopPropagation()
      setOpenTransferModal(true)
    }}
  >
    ⇄ Transferência
        </button>

        <button
          className="button-primary"
          onClick={(e) => {
            e.stopPropagation()

            // Limpa qualquer edição anterior
            setEditingTransaction(null)

            // Limpa os campos do formulário
            resetForm()

            // Abre o modal de criação
            setOpenModal(true)
          }}
        >
          + Nova Transação
        </button>

      </div>
    </div>

      {/* FILTROS */}

      <div
        className="card-hover"
        style={{
          padding: "16px",
          marginBottom: "16px",
          display: "flex",
          gap: "12px",
          flexWrap: "wrap"
        }}
      >

        <select
          value={filterType}
          onChange={(e) => {
          setFilterType(e.target.value)
          setPage(1)
        }}
        >
          <option value="">Todos os tipos</option>
          <option value="income">Receitas</option>
          <option value="expense">Despesas</option>
        </select>

        <select
          value={filterCategoryId}
          onChange={(e) => setFilterCategoryId(e.target.value)}
        >
          <option value="">Todas categorias</option>

          {categories.map(cat => (
            <option key={cat.id} value={cat.id}>
              {cat.name}
            </option>
          ))}
        </select>

        <select
          value={filterStatus}
          onChange={(e) => setFilterStatus(e.target.value)}
        >
          <option value="">Todos status</option>
          <option value="confirmed">Confirmado</option>
          <option value="pending">Pendente</option>
        </select>

        {/* Período (datas inclusivas); cada campo limita o outro */}
        <label style={{ display: "flex", alignItems: "center", gap: "6px" }}>
          De
          <input
            type="date"
            value={filterStartDate}
            max={filterEndDate || undefined}
            onChange={(e) => {
              setFilterStartDate(e.target.value)
              setPage(1)
            }}
          />
        </label>

        <label style={{ display: "flex", alignItems: "center", gap: "6px" }}>
          Até
          <input
            type="date"
            value={filterEndDate}
            min={filterStartDate || undefined}
            onChange={(e) => {
              setFilterEndDate(e.target.value)
              setPage(1)
            }}
          />
        </label>

        {(filterStartDate || filterEndDate) && (
          <button
            className="button-secondary"
            onClick={() => {
              setFilterStartDate("")
              setFilterEndDate("")
              setPage(1)
            }}
          >
            Limpar datas
          </button>
        )}

      </div>

      {/* TABELA */}

      <div className="card-hover">

        <table style={{ width: "100%", borderCollapse: "collapse" }}>

          <thead style={{ background: "#f9fafb" }}>
            <tr>
              <th style={{ padding: "12px 16px", textAlign: "left" }}>Data</th>
              <th style={{ padding: "12px 16px", textAlign: "left" }}>Descrição</th>
              <th style={{ padding: "12px 16px", textAlign: "left" }}>Categoria</th>
              <th style={{ padding: "12px 16px", textAlign: "left" }}>Receita</th>
              <th style={{ padding: "12px 16px", textAlign: "left" }}>Despesa</th>
              <th style={{ padding: "12px 16px", textAlign: "left" }}>Status</th>
              <th style={{ padding: "12px 16px" }}>Ações</th>
            </tr>
          </thead>

          <tbody>

            {transactions.map((t) => {

              const formatDate = (date: string) => {
                const [year, month, day] = date.split("-")
                return `${day}/${month}/${year}`
              }

              const dateFormatted = formatDate(t.date)

              const displayAmount =
                t.type === "expense"
                  ? formatCurrency(Math.abs(Number(t.amount)))
                  : formatCurrency(t.amount)

              return (

                <tr key={t.id} className="table-row">

                  <td style={{ padding: "12px 16px" }}>{dateFormatted}</td>

                  <td style={{ padding: "12px 16px" }}>
                    {t.transfer_id ? "⇄ " : ""}{t.description || "Sem descrição"}
                  </td>

                  <td style={{ padding: "12px 16px", color: "#6b7280" }}>
                    {t.category?.name || getCategoryName(t.category_id)}
                  </td>

                  <td style={{ padding: "12px 16px", color: "#16a34a", fontWeight: 600 }}>
                    {t.type === "income" ? displayAmount : ""}
                  </td>

                  <td style={{ padding: "12px 16px", color: "#dc2626", fontWeight: 600 }}>
                    {t.type === "expense" ? displayAmount : ""}
                  </td>

                  <td style={{ padding: "12px 16px" }}>
                    {getStatusBadge(t.status)}
                  </td>

                  <td style={{ padding: "12px 16px", position: "relative" }}>

                    <button
                      onClick={(e) => {
                        e.stopPropagation()
                        toggleMenu(t.id)
                      }}
                      style={{
                        border: "none",
                        background: "transparent",
                        cursor: "pointer",
                        fontSize: "18px",
                        padding: "4px 8px"
                      }}
                    >
                      ⋮
                    </button>

                    {openMenuId === t.id && (

                      <div
                        onClick={(e) => e.stopPropagation()}
                        style={{
                          position: "absolute",
                          right: 0,
                          top: "28px",
                          background: "white",
                          border: "1px solid #e5e7eb",
                          borderRadius: "6px",
                          width: "160px",
                          boxShadow: "0 4px 12px rgba(0,0,0,0.1)",
                          display: "flex",
                          flexDirection: "column",
                          zIndex: 50
                        }}
                      >

                        {t.status === "pending" && (
                          <button
                            onClick={async () => {
                              await confirmTransaction(t.id)
                              setOpenMenuId(null)
                            }}
                            style={menuItem}
                          >
                            ✔ Conciliar
                          </button>
                        )}

                        {!t.transfer_id && (
                          <button
                            onClick={() => editTransaction(t)}
                            style={menuItem}
                          >
                            ✏️ Editar
                          </button>
                        )}

                        <button
                          onClick={async () => {
                            await deleteTransaction(t.id)
                            setOpenMenuId(null)
                          }}
                          style={{ ...menuItem, color: "#ef4444" }}
                        >
                          🗑 Excluir
                        </button>

                      </div>

                    )}

                  </td>

                </tr>

              )

            })}

          </tbody>

        </table>

      </div>

      {/* PAGINAÇÃO */}

      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          marginTop: "16px"
        }}
      >

        <div>

          <label style={{ marginRight: 8 }}>Itens por página:</label>

          <select
            value={limit}
            onChange={(e) => {
              setLimit(Number(e.target.value))
              setPage(1)
            }}
          >
            <option value={10}>10</option>
            <option value={20}>20</option>
            <option value={50}>50</option>
          </select>

        </div>

        <div style={{ display: "flex", gap: 10, alignItems: "center" }}>

          <button
            className="button-secondary"
            disabled={page <= 1}
            onClick={() => setPage(prev => prev - 1)}
          >
            ← Anterior
          </button>

          <span>
            Página {page} de {totalPages}
          </span>

          <button
            className="button-secondary"
            disabled={page >= totalPages}
            onClick={() => setPage(prev => prev + 1)}
          >
            Próxima →
          </button>

        </div>

      </div>

      {/* MODAL */}

      {openModal && (

        <div
          className="modal-overlay"
          onClick={() => {
            setOpenModal(false)
            setEditingTransaction(null)
            resetForm()
          }}
        >

          <div
            className="modal-container"
            onClick={(e) => e.stopPropagation()}
          >

            <div className="modal-header">
              <h2>
                {editingTransaction
                ? "Editar Transação"
                : "Nova Transação"}
                </h2>

              <button
                className="modal-close"
                onClick={() => setOpenModal(false)}
              >
                ✕
              </button>
            </div>

            <div className="modal-grid">

              <div className="form-group">
                <label>Conta</label>

                <select
                  value={accountId}
                  onChange={(e) => setAccountId(e.target.value)}
                >
                  <option value="">Selecione</option>

                  {accounts.map(acc => (
                    <option key={acc.id} value={acc.id}>
                      {acc.name}
                    </option>
                  ))}
                </select>
              </div>

              <div className="form-group">
                <label>Categoria</label>

                <select
                  value={categoryId}
                  onChange={(e) => setCategoryId(e.target.value)}
                >
                  <option value="">Sem categoria</option>

                  {categories.map(cat => (
                    <option key={cat.id} value={cat.id}>
                      {cat.name}
                    </option>
                  ))}
                </select>
              </div>

              <div className="form-group">
                <label>Tipo</label>

                <select
                  value={type}
                  onChange={(e) =>
                    setType(e.target.value as "income" | "expense")
                  }
                >
                  <option value="income">Receita</option>
                  <option value="expense">Despesa</option>
                </select>
              </div>

              <div className="form-group">
                <label>Data</label>

                <input
                  type="date"
                  value={date}
                  onChange={(e) => setDate(e.target.value)}
                />
              </div>

              <div className="form-group">
                <label>Valor</label>

                <input
                  type="text"
                  inputMode="decimal"
                  placeholder="0,00"
                  value={amount}
                  onChange={(e) => setAmount(e.target.value)}
                />
              </div>

            </div>

            <div className="form-group">
              <label>Descrição</label>

              <input
                placeholder="Descrição da transação"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
              />
            </div>

            <div
              style={{
                display: "flex",
                justifyContent: "flex-end",
                gap: "10px",
                marginTop: "20px"
              }}
            >

              <button
                className="button-secondary"
                onClick={() => setOpenModal(false)}
              >
                Cancelar
              </button>

              <button
                className="button-primary"
                onClick={
                  editingTransaction
                    ? updateTransaction
                    : createTransaction
                }
              >
                {editingTransaction
                  ? "Salvar Alterações"
                  : "Adicionar Transação"}
              </button>

            </div>

          </div>

        </div>

            )}

      {/* MODAL TRANSFERÊNCIA */}

      {openTransferModal && (

        <div className="modal-overlay" onClick={() => setOpenTransferModal(false)}>

          <div
            className="modal-container"
            onClick={(e) => e.stopPropagation()}
          >

            <div className="modal-header">
              <h2>Transferência</h2>

              <button
                className="modal-close"
                onClick={() => setOpenTransferModal(false)}
              >
                ✕
              </button>
            </div>

            <div className="modal-grid">

              <div className="form-group">
                <label>Conta origem</label>

                <select
                  value={transferFrom}
                  onChange={(e) => setTransferFrom(e.target.value)}
                >
                  <option value="">Selecione</option>

                  {accounts.map(acc => (
                    <option key={acc.id} value={acc.id}>
                      {acc.name}
                    </option>
                  ))}
                </select>
              </div>

              <div className="form-group">
                <label>Conta destino</label>

                <select
                  value={transferTo}
                  onChange={(e) => setTransferTo(e.target.value)}
                >
                  <option value="">Selecione</option>

                  {accounts.map(acc => (
                    <option key={acc.id} value={acc.id}>
                      {acc.name}
                    </option>
                  ))}
                </select>
              </div>

              <div className="form-group">
                <label>Valor</label>

                <input
                  type="text"
                  inputMode="decimal"
                  placeholder="0,00"
                  value={transferAmount}
                  onChange={(e) => setTransferAmount(e.target.value)}
                />
              </div>

              <div className="form-group">
                <label>Data</label>

                <input
                  type="date"
                  value={transferDate}
                  onChange={(e) => setTransferDate(e.target.value)}
                />
              </div>

            </div>

            <div className="form-group">
              <label>Descrição</label>

              <input
                placeholder="Descrição da transferência"
                value={transferDescription}
                onChange={(e) => setTransferDescription(e.target.value)}
              />
            </div>

            <div
              style={{
                display: "flex",
                justifyContent: "flex-end",
                gap: "10px",
                marginTop: "20px"
              }}
            >

              <button
                className="button-secondary"
                onClick={() => {
                  setOpenModal(false)
                  setEditingTransaction(null)
                  resetForm()
                }}
              >
                Cancelar
              </button>

              <button
                className="button-primary"
                onClick={createTransfer}
              >
                Transferir
              </button>

            </div>

          </div>

        </div>

      )}

    </div>

  )

}

