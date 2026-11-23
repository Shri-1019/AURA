
function SettingsPage() {
  return (
    <main className="page-container">

      <div className="page-heading">
        <h1>Settings</h1>
        <p>Customise your AURA experience.</p>
      </div>

      <section className="settings-section">
        <h2>General Settings</h2>

        <div className="setting-item">
          <div>
            <strong>Appearance</strong>
            <p>Choose your preferred application theme.</p>
          </div>

          <span>Dark Mode</span>
        </div>

        <div className="setting-item">
          <div>
            <strong>AI Model</strong>
            <p>Select the model used by AURA.</p>
          </div>

          <span>Default Model</span>
        </div>
      </section>

      <section className="settings-section">
        <h2>Privacy</h2>

        <div className="setting-item">
          <div>
            <strong>Memory</strong>
            <p>Manage how AURA uses conversation memory.</p>
          </div>

          <span>Coming Soon</span>
        </div>
      </section>

    </main>
  )
}

export default SettingsPage
