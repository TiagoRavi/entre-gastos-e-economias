import { useEffect, useState } from "react"
import { api } from "../../../api/client"
import { apiErrorMessage } from "../../../shared/utils/apiError"
import "../categories.css"

type CategoryType = "income" | "expense"

interface Category {
  id: number
  name: string
  type: CategoryType
}

// A API já devolve ordenado por nome.
const fetchCategories = async (): Promise<Category[]> => {
  const response = await api.get("/categories/")
  return response.data
}

const COLUMNS: { type: CategoryType; title: string; empty: string }[] = [
  { type: "expense", title: "Despesas", empty: "Nenhuma categoria de despesa." },
  { type: "income", title: "Receitas", empty: "Nenhuma categoria de receita." }
]

export default function Categories() {
  const [categories, setCategories] = useState<Category[]>([])
  const [loadError, setLoadError] = useState(false)

  // Criação
  const [name, setName] = useState("")
  const [type, setType] = useState<CategoryType>("expense")
  const [creating, setCreating] = useState(false)
  const [createError, setCreateError] = useState<string | null>(null)

  // Edição do nome (uma linha por vez)
  const [editingId, setEditingId] = useState<number | null>(null)
  const [editName, setEditName] = useState("")
  const [editError, setEditError] = useState<string | null>(null)
  const [savingEdit, setSavingEdit] = useState(false)

  const [actionError, setActionError] = useState<string | null>(null)

  const loadCategories = async () => {
    setCategories(await fetchCategories())
  }

  // Carga inicial: o estado é aplicado no callback da promise, não
  // de forma síncrona dentro do efeito (regra do React Compiler).
  useEffect(() => {
    fetchCategories()
      .then(setCategories)
      .catch((error) => {
        console.error("Erro ao carregar categorias", error)
        setLoadError(true)
      })
  }, [])

  const createCategory = async (e: React.FormEvent) => {
    e.preventDefault()
    setCreating(true)
    setCreateError(null)
    try {
      // Nome é validado pela API (vazio, tamanho, repetido)
      await api.post("/categories/", { name, type })
      setName("")
      await loadCategories()
    } catch (error) {
      setCreateError(apiErrorMessage(error, "Não foi possível criar a categoria."))
    } finally {
      setCreating(false)
    }
  }

  const startEdit = (category: Category) => {
    setEditingId(category.id)
    setEditName(category.name)
    setEditError(null)
  }

  const cancelEdit = () => {
    setEditingId(null)
    setEditError(null)
  }

  const saveEdit = async (category: Category) => {
    if (editName === category.name) {
      cancelEdit()
      return
    }
    setSavingEdit(true)
    setEditError(null)
    try {
      await api.put(`/categories/${category.id}`, { name: editName })
      setEditingId(null)
      await loadCategories()
    } catch (error) {
      setEditError(apiErrorMessage(error, "Não foi possível renomear a categoria."))
    } finally {
      setSavingEdit(false)
    }
  }

  const deleteCategory = async (category: Category) => {
    const ok = confirm(
      `Excluir a categoria "${category.name}"?\n\n` +
      "As transações dela continuam existindo, mas ficam \"Sem categoria\", " +
      "e os orçamentos dessa categoria são apagados."
    )
    if (!ok) return
    setActionError(null)
    try {
      await api.delete(`/categories/${category.id}`)
      await loadCategories()
    } catch (error) {
      setActionError(apiErrorMessage(error, "Não foi possível excluir a categoria."))
    }
  }

  return (
    <div className="categories-page">
      <header>
        <h1 style={{ margin: 0 }}>Categorias</h1>
        <p className="categories-muted">Organize receitas e despesas. Renomear não altera os lançamentos.</p>
      </header>

      <form className="card category-form" onSubmit={createCategory} noValidate>
        <div className="form-group category-form-name">
          <label htmlFor="category-name">Nome</label>
          <input
            id="category-name"
            placeholder="Ex.: Mercado"
            maxLength={100}
            value={name}
            onChange={(e) => setName(e.target.value)}
          />
        </div>

        <div className="form-group">
          <label htmlFor="category-type">Tipo</label>
          <select
            id="category-type"
            value={type}
            onChange={(e) => setType(e.target.value as CategoryType)}
          >
            <option value="expense">Despesa</option>
            <option value="income">Receita</option>
          </select>
        </div>

        <button type="submit" className="button-primary" disabled={creating}>
          {creating ? "Criando…" : "Criar categoria"}
        </button>

        {createError && <p className="categories-alert" role="alert">{createError}</p>}
      </form>

      {loadError && <p className="categories-alert" role="alert">Não foi possível carregar as categorias.</p>}
      {actionError && <p className="categories-alert" role="alert">{actionError}</p>}

      <div className="categories-columns">
        {COLUMNS.map((column) => {
          const items = categories.filter((c) => c.type === column.type)
          return (
            <section key={column.type} className={`card category-column is-${column.type}`}>
              <h2>
                {column.title} <span className="category-count">{items.length}</span>
              </h2>

              {items.length === 0 && <p className="categories-muted">{column.empty}</p>}

              <ul className="category-list">
                {items.map((category) => (
                  <li key={category.id} className="category-row">
                    {editingId === category.id ? (
                      <form
                        className="category-edit"
                        onSubmit={(e) => {
                          e.preventDefault()
                          saveEdit(category)
                        }}
                      >
                        <input
                          aria-label={`Novo nome para ${category.name}`}
                          value={editName}
                          maxLength={100}
                          autoFocus
                          onChange={(e) => setEditName(e.target.value)}
                          onKeyDown={(e) => {
                            if (e.key === "Escape") cancelEdit()
                          }}
                        />
                        <div className="category-actions">
                          <button type="submit" className="button-primary small" disabled={savingEdit}>
                            {savingEdit ? "Salvando…" : "Salvar"}
                          </button>
                          <button type="button" className="link-muted" onClick={cancelEdit}>
                            Cancelar
                          </button>
                        </div>
                        {editError && <p className="categories-alert" role="alert">{editError}</p>}
                      </form>
                    ) : (
                      <>
                        <span className="category-name">{category.name}</span>
                        <div className="category-actions">
                          <button
                            type="button"
                            className="link-action"
                            onClick={() => startEdit(category)}
                            aria-label={`Editar nome de ${category.name}`}
                          >
                            Editar
                          </button>
                          <button
                            type="button"
                            className="link-danger"
                            onClick={() => deleteCategory(category)}
                            aria-label={`Excluir ${category.name}`}
                          >
                            Excluir
                          </button>
                        </div>
                      </>
                    )}
                  </li>
                ))}
              </ul>
            </section>
          )
        })}
      </div>
    </div>
  )
}
