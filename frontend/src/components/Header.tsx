
type HeaderProps = {
  title: string
  modelName?: string
}

function Header({ title, modelName = 'AURA AI' }: HeaderProps) {
  return (
    <header className="top-bar">
      <div className="header-title">
        <h3>{title}</h3>
      </div>

      <div className="header-actions">
        <span className="model-label">
          <span className="status-dot"></span>
          {modelName}
        </span>
      </div>
    </header>
  )
}

export default Header
