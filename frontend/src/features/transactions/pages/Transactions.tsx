import { useEffect, useState } from "react"
import { api } from "../../../api/client"
import { apiErrorMessage } from "../../../shared/utils/apiError"
import { formatBRL, withoutSign } from "../../../shared/utils/money"
import TransactionFormModal from "../components/TransactionFormModal"
import TransferFormModal from "../components/TransferFormModal"
import type { Account, Category, Transaction } from "../types"
import "../transactions.css"

type Filters = {
  type: string
  accountId: string
  categoryId: string
  status: string
  startDate: string // AAAA-MM-DD, inclusivo ("" = sem limite)
  endDate: string   // AAAA-MM-DD, inclusivo ("" = sem limite)
}

const NO_FILTERS: Filters = { type: "", accountId: "", categoryId: "", status: "", startDate: "", endDate: "" }

type Page = { items: Transaction[]; total: number; pages: number }

const fetchTransactions = async (filters: Filters, page: number, limit: number): Promise<Page> => {
  const res = await api.get("/transactions/", {
    params: {
      page,
      limit,
      transaction_type: filters.type || undefined,
      account_id: filters.accountId || undefined,
      category_id: filters.categoryId || undefined,
      status: filters.status || undefined,
      start_date: filters.startDate || undefined,
      end_date: filters.endDate || undefined
    }
  })
  return { items: res.data.items ?? [], total: res.data.total ?? 0, pages: res.data.pages ?? 1 }
}

// "2026-12-06" → "06/12/2026"
const formatDate = (date: string) => {
  const [year, month, day] = date.split("-")
  return `${day}/${month}/${year}`
}

export default function Transactions() {
  const [accounts, setAccounts] = useState<Account[]>([])
  const [categories, setCategories] = useState<Category[]>([])

  const [filters, setFilters] = useState<Filters>(NO_FILTERS)
  const [page, setPage] = useState(1)
  const [limit, setLimit] = useState(10)
  const [data, setData] = useState<Page | null>(null)
  const [loadError, setLoadError] = useState(false)
  const [reloadKey, setReloadKey] = useState(0)

  const [openMenuId, setOpenMenuId] = useState<number | null>(null)
  const [actionError, setActionError] = useState<string | null>(null)

  // Modais: undefined = fechado; null = nova transação
  const [editing, setEditing] = useState<Transaction | null | undefined>(undefined)
  const [transferOpen, setTransferOpen] = useState(false)

  // Contas e categorias: só na montagem. O estado é aplicado no callback
  // da promise, não de forma síncrona no efeito (regra do React Compiler).
  useEffect(() => {
    Promise.all([api.get("/accounts/"), api.get("/categories/")])
      .then(([accountsRes, categoriesRes]) => {
        setAccounts(accountsRes.data)
        setCategories(categoriesRes.data)
      })
      .catch((error) => console.error("Erro ao carregar contas e categorias", error))
  }, [])

  // Transações: na montagem e sempre que a página, os filtros ou os dados mudam.
  useEffect(() => {
    let ignore = false
    fetchTransactions(filters, page, limit)
      .then((result) => {
        if (ignore) return
        setData(result)
        setLoadError(false)
      })
      .catch((error) => {
        if (ignore) return
        console.error("Erro ao carregar transações", error)
        setLoadError(true)
      })
    return () => {
      ignore = true
    }
  }, [filters, page, limit, reloadKey])

  const reload = () => setReloadKey((k) => k + 1)

  // Qualquer filtro novo volta para a página 1.
  const updateFilter = (key: keyof Filters, value: string) => {
    setFilters((current) => {
      const next = { ...current, [key]: value }
      // Ao trocar o tipo, a categoria escolhida pode não ser mais desse tipo.
      if (key === "type" && value) {
        const cat = categories.find((c) => String(c.id) === current.categoryId)
        if (cat && cat.type !== value) next.categoryId = ""
      }
      return next
    })
    setPage(1)
  }

  const hasFilters = Object.values(filters).some(Boolean)

  const filterCategories = filters.type ? categories.filter((c) => c.type === filters.type) : categories

  const accountName = (id: number) => accounts.find((a) => a.id === id)?.name ?? "Conta arquivada"

  const categoryName = (t: Transaction) => {
    if (t.transfer_id) return "Transferência"
    if (!t.category_id) return "Sem categoria"
    return categories.find((c) => c.id === t.category_id)?.name ?? "Sem categoria"
  }

  const runAction = async (action: () => Promise<unknown>, fallback: string) => {
    setOpenMenuId(null)
    setActionError(null)
    try {
      await action()
      reload()
    } catch (error) {
      setActionError(apiErrorMessage(error, fallback))
    }
  }

  const confirmTransaction = (t: Transaction) =>
    runAction(() => api.patch(`/transactions/${t.id}/confirm`), "Não foi possível conciliar a transação.")

  const deleteTransaction = (t: Transaction) => {
    const msg = t.transfer_id
      ? "Excluir esta transferência? As duas pontas (saída e entrada) serão excluídas."
      : "Excluir esta transação?"
    if (!confirm(msg)) {
      setOpenMenuId(null)
      return
    }
    runAction(() => api.delete(`/transactions/${t.id}`), "Não foi possível excluir a transação.")
  }

  const closeModals = () => {
    setEditing(undefined)
    setTransferOpen(false)
  }

  const savedFromModal = () => {
    closeModals()
    reload()
  }

  return (
    <div className="transactions-page" onClick={() => setOpenMenuId(null)}>
      <header className="tx-header">
        <div>
          <h1 style={{ margin: 0 }}>Transações</h1>
          <p className="tx-muted">Receitas, despesas e transferências entre suas contas.</p>
        </div>
        <div className="tx-header-actions">
          <button type="button" className="button-secondary" onClick={() => setTransferOpen(true)}>
            ⇄ Transferência
          </button>
          <button type="button" className="button-primary" onClick={() => setEditing(null)}>
            + Nova transação
          </button>
        </div>
      </header>

      {/* FILTROS */}
      <section className="card tx-filters" aria-label="Filtros">
        <div className="form-group">
          <label htmlFor="f-type">Tipo</label>
          <select id="f-type" value={filters.type} onChange={(e) => updateFilter("type", e.target.value)}>
            <option value="">Todos</option>
            <option value="expense">Despesas</option>
            <option value="income">Receitas</option>
          </select>
        </div>

        <div className="form-group">
          <label htmlFor="f-account">Conta</label>
          <select id="f-account" value={filters.accountId} onChange={(e) => updateFilter("accountId", e.target.value)}>
            <option value="">Todas</option>
            {accounts.map((acc) => (
              <option key={acc.id} value={acc.id}>{acc.name}</option>
            ))}
          </select>
        </div>

        <div className="form-group">
          <label htmlFor="f-category">Categoria</label>
          <select id="f-category" value={filters.categoryId} onChange={(e) => updateFilter("categoryId", e.target.value)}>
            <option value="">Todas</option>
            {filterCategories.map((cat) => (
              <option key={cat.id} value={cat.id}>{cat.name}</option>
            ))}
          </select>
        </div>

        <div className="form-group">
          <label htmlFor="f-status">Status</label>
          <select id="f-status" value={filters.status} onChange={(e) => updateFilter("status", e.target.value)}>
            <option value="">Todos</option>
            <option value="confirmed">Confirmado</option>
            <option value="pending">Pendente</option>
          </select>
        </div>

        <div className="form-group">
          <label htmlFor="f-start">De</label>
          <input
            id="f-start"
            type="date"
            value={filters.startDate}
            max={filters.endDate || undefined}
            onChange={(e) => updateFilter("startDate", e.target.value)}
          />
        </div>

        <div className="form-group">
          <label htmlFor="f-end">Até</label>
          <input
            id="f-end"
            type="date"
            value={filters.endDate}
            min={filters.startDate || undefined}
            onChange={(e) => updateFilter("endDate", e.target.value)}
          />
        </div>

        {hasFilters && (
          <button
            type="button"
            className="tx-clear"
            onClick={() => {
              setFilters(NO_FILTERS)
              setPage(1)
            }}
          >
            Limpar filtros
          </button>
        )}
      </section>

      {loadError && <p className="tx-alert" role="alert">Não foi possível carregar as transações.</p>}
      {actionError && <p className="tx-alert" role="alert">{actionError}</p>}

      {/* LISTA: tabela no desktop, cards no celular (transactions.css) */}
      <section className="card tx-list" aria-label="Transações">
        {data === null && !loadError && <p className="tx-muted tx-empty">Carregando…</p>}

        {data?.items.length === 0 && (
          <div className="tx-empty">
            <strong>{hasFilters ? "Nenhuma transação com esses filtros." : "Nenhuma transação ainda."}</strong>
            <span className="tx-muted">
              {hasFilters ? "Tente mudar ou limpar os filtros." : "Use \"+ Nova transação\" para registrar a primeira."}
            </span>
          </div>
        )}

        {data && data.items.length > 0 && (
          <table className="tx-table">
            <thead>
              <tr>
                <th>Data</th>
                <th>Descrição</th>
                <th>Conta</th>
                <th>Categoria</th>
                <th className="tx-right">Valor</th>
                <th>Status</th>
                <th><span className="sr-only">Ações</span></th>
              </tr>
            </thead>
            <tbody>
              {data.items.map((t) => (
                <tr key={t.id}>
                  <td className="tx-date">{formatDate(t.date)}</td>

                  <td className="tx-description">
                    {t.transfer_id && <span className="tx-transfer-icon" aria-hidden="true">⇄ </span>}
                    {t.description || <span className="tx-muted">Sem descrição</span>}
                    {/* só no celular: as colunas Data/Conta/Categoria somem */}
                    <span className="tx-meta">
                      {formatDate(t.date)} · {accountName(t.account_id)} · {categoryName(t)}
                    </span>
                  </td>

                  <td className="tx-account">{accountName(t.account_id)}</td>

                  <td className="tx-category">{categoryName(t)}</td>

                  <td className={`tx-amount tx-right ${t.type === "income" ? "is-income" : "is-expense"}`}>
                    <span aria-hidden="true">{t.type === "income" ? "↑ " : "↓ "}</span>
                    <span className="sr-only">{t.type === "income" ? "Receita de " : "Despesa de "}</span>
                    {formatBRL(withoutSign(t.amount))}
                  </td>

                  <td className="tx-status">
                    <span className={`tx-badge ${t.status === "confirmed" ? "is-confirmed" : "is-pending"}`}>
                      {t.status === "confirmed" ? "Confirmado" : "Pendente"}
                    </span>
                  </td>

                  <td className="tx-actions">
                    <button
                      type="button"
                      className="tx-menu-button"
                      aria-label={`Ações para ${t.description || "transação"} de ${formatDate(t.date)}`}
                      aria-expanded={openMenuId === t.id}
                      onClick={(e) => {
                        e.stopPropagation()
                        setOpenMenuId((current) => (current === t.id ? null : t.id))
                      }}
                    >
                      ⋮
                    </button>

                    {openMenuId === t.id && (
                      <div className="tx-menu" role="menu" onClick={(e) => e.stopPropagation()}>
                        {t.status === "pending" && (
                          <button type="button" role="menuitem" onClick={() => confirmTransaction(t)}>
                            ✔ Conciliar
                          </button>
                        )}
                        {/* transferência é editada em par; aqui só exclui */}
                        {!t.transfer_id && (
                          <button
                            type="button"
                            role="menuitem"
                            onClick={() => {
                              setOpenMenuId(null)
                              setEditing(t)
                            }}
                          >
                            ✏️ Editar
                          </button>
                        )}
                        <button type="button" role="menuitem" className="is-danger" onClick={() => deleteTransaction(t)}>
                          🗑 Excluir
                        </button>
                      </div>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>

      {/* PAGINAÇÃO */}
      {data && data.total > 0 && (
        <nav className="tx-pagination" aria-label="Paginação">
          <span className="tx-muted">
            {data.total} {data.total === 1 ? "transação" : "transações"}
          </span>

          <div className="tx-pages">
            <button type="button" className="button-secondary" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>
              ← Anterior
            </button>
            <span>Página {page} de {data.pages}</span>
            <button
              type="button"
              className="button-secondary"
              disabled={page >= data.pages}
              onClick={() => setPage((p) => p + 1)}
            >
              Próxima →
            </button>
          </div>

          <label className="tx-per-page">
            Por página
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
          </label>
        </nav>
      )}

      {editing !== undefined && (
        <TransactionFormModal
          key={editing?.id ?? "new"}
          accounts={accounts}
          categories={categories}
          transaction={editing}
          onClose={closeModals}
          onSaved={savedFromModal}
        />
      )}

      {transferOpen && (
        <TransferFormModal accounts={accounts} onClose={closeModals} onSaved={savedFromModal} />
      )}
    </div>
  )
}
