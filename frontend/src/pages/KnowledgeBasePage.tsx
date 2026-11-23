
function KnowledgeBasePage() {
  return (
    <main className="page-container">

      <div className="page-heading">
        <h1>Knowledge Base</h1>
        <p>Manage your documents and knowledge sources.</p>
      </div>

      <section className="upload-section">
        <div className="upload-icon">📁</div>

        <h2>Upload your documents</h2>

        <p>
          Add PDF, DOCX or TXT documents
          to build your personal knowledge base.
        </p>

        <button className="primary-button" disabled>
          Upload Documents
        </button>

        <small>Document upload functionality coming soon.</small>
      </section>

      <section className="documents-section">
        <h2>Your Documents</h2>
        <p>No documents uploaded yet.</p>
      </section>

    </main>
  )
}

export default KnowledgeBasePage
