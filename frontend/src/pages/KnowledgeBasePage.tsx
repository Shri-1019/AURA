
import { useEffect, useRef, useState } from 'react'
import {
  uploadDocument,
  getDocuments,
  type Document,
} from '../services/api'

function KnowledgeBasePage() {
  const fileInputRef = useRef<HTMLInputElement>(null)

  const [documents, setDocuments] = useState<Document[]>([])
  const [loading, setLoading] = useState(true)
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const loadDocuments = async () => {
    try {
      setError('')
      const result = await getDocuments()
      setDocuments(result.documents)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not load documents')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadDocuments()
  }, [])

  const handleUpload = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0]
    if (!file) return

    setError('')
    setSuccess('')

    const allowedExtensions = ['pdf', 'docx', 'txt']
    const extension = file.name.split('.').pop()?.toLowerCase()

    if (!extension || !allowedExtensions.includes(extension)) {
      setError('Only PDF, DOCX and TXT files are supported.')
      event.target.value = ''
      return
    }

    if (file.size > 10 * 1024 * 1024) {
      setError('File size must not exceed 10 MB.')
      event.target.value = ''
      return
    }

    setUploading(true)

    try {
      const result = await uploadDocument(file)
      setSuccess(result.message || 'Document uploaded successfully!')
      await loadDocuments()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Upload failed')
    } finally {
      setUploading(false)
      event.target.value = ''
    }
  }

  return (
    <main className="page-container">
      <div className="page-heading">
        <h1>Knowledge Base</h1>
        <p>Manage your documents and knowledge sources.</p>
      </div>

      <section className="upload-section">
        <div className="upload-icon">📄</div>

        <h2>Upload your documents</h2>

        <p>
          Add PDF, DOCX or TXT documents
          to build your personal knowledge base.
        </p>

        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf,.docx,.txt"
          hidden
          onChange={handleUpload}
        />

        <button
          className="primary-button"
          disabled={uploading}
          onClick={() => fileInputRef.current?.click()}
        >
          {uploading ? 'Uploading...' : 'Upload Documents'}
        </button>

        <small>PDF, DOCX or TXT · Maximum 10 MB</small>

        {error && <p role="alert" style={{ color: '#dc3545' }}>{error}</p>}
        {success && <p role="status" style={{ color: '#198754' }}>{success}</p>}
      </section>

      <section className="documents-section">
        <h2>Your Documents ({documents.length})</h2>

        {loading ? (
          <p>Loading documents...</p>
        ) : documents.length === 0 ? (
          <p>No documents uploaded yet.</p>
        ) : (
          <div>
            {documents.map((document, index) => (
              <div key={document.document_id ?? index}>
                <strong>{document.file_name}</strong>
                <small>
                  {document.created_at
                    ? new Date(document.created_at).toLocaleString()
                    : 'Date unavailable'}
                </small>
              </div>
            ))}
          </div>
        )}
      </section>
    </main>
  )
}

export default KnowledgeBasePage
