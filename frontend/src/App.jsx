import React, { useState } from 'react'
import { FileText, Upload, Search } from 'lucide-react'
import './App.css'

function App() {
  const [documents, setDocuments] = useState([])
  const [isUploading, setIsUploading] = useState(false)

  const handleFileUpload = async (event) => {
    const file = event.target.files[0]
    if (!file) return

    setIsUploading(true)
    
    const formData = new FormData()
    formData.append('file', file)
    formData.append('source_type', 'STATE_DISCOVERY') // Default for now

    try {
      const response = await fetch('/api/v1/ingest', {
        method: 'POST',
        body: formData,
      })

      if (response.ok) {
        const result = await response.json()
        console.log('Document uploaded:', result.document_id)
        // Refresh documents list
        fetchDocuments()
      } else {
        console.error('Upload failed:', response.statusText)
      }
    } catch (error) {
      console.error('Upload error:', error)
    } finally {
      setIsUploading(false)
    }
  }

  const fetchDocuments = async () => {
    try {
      const response = await fetch('/api/v1/documents')
      if (response.ok) {
        const docs = await response.json()
        setDocuments(docs)
      }
    } catch (error) {
      console.error('Error fetching documents:', error)
    }
  }

  React.useEffect(() => {
    fetchDocuments()
  }, [])

  return (
    <div className="App">
      <header className="app-header">
        <h1>
          <FileText size={32} />
          FactualLM
        </h1>
        <p>Fact-focused legal document discovery pipeline</p>
      </header>

      <main className="main-content">
        <div className="upload-section">
          <h2>
            <Upload size={24} />
            Upload Documents
          </h2>
          <div className="upload-area">
            <input
              type="file"
              accept=".pdf,.docx,.xlsx,.txt,.csv"
              onChange={handleFileUpload}
              disabled={isUploading}
              style={{ display: 'none' }}
              id="file-input"
            />
            <label htmlFor="file-input" className={`upload-button ${isUploading ? 'uploading' : ''}`}>
              {isUploading ? 'Uploading...' : 'Choose File'}
            </label>
            <p>Supported formats: PDF, DOCX, XLSX, TXT, CSV</p>
          </div>
        </div>

        <div className="documents-section">
          <h2>
            <Search size={24} />
            Documents ({documents.length})
          </h2>
          {documents.length === 0 ? (
            <p>No documents uploaded yet.</p>
          ) : (
            <div className="documents-list">
              {documents.map((doc) => (
                <div key={doc.id} className="document-card">
                  <div className="document-info">
                    <h3>{doc.filename}</h3>
                    <p>Type: {doc.source_type}</p>
                    <p>Pages: {doc.pages}</p>
                    <p>Uploaded: {new Date(doc.uploaded_at).toLocaleDateString()}</p>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </main>

      <footer className="app-footer">
        <p>FactualLM v0.1.0 - Local-first document processing</p>
      </footer>
    </div>
  )
}

export default App