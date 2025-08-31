# FactualLM Security Documentation

## Overview

FactualLM handles sensitive legal documents and must maintain the highest security standards. This document outlines our security model, threat analysis, and implementation guidelines.

## Security Principles

### 1. Local-First Processing
- **No External Data Transfer**: All document processing happens locally by default
- **Offline Operation**: System functions without internet connectivity
- **User Control**: Users explicitly opt-in to any external integrations

### 2. Defense in Depth
- **Multiple Security Layers**: Input validation, access controls, data encryption
- **Fail-Safe Defaults**: Secure configurations by default
- **Principle of Least Privilege**: Minimal permissions for all operations

### 3. Data Protection
- **Sensitive Data Handling**: Legal documents contain PII and privileged information
- **Retention Controls**: Configurable data retention and deletion
- **Audit Logging**: Complete audit trail for sensitive operations

## Threat Model

### Assets
1. **Legal Documents**: Confidential case files, evidence, privileged communications
2. **Extracted Facts**: Structured data derived from documents
3. **System Access**: Administrative controls and configuration
4. **Client Data**: Information about legal cases and parties

### Threats

#### External Threats
1. **Malicious File Upload**: Malware embedded in documents
2. **Network Attacks**: If system is network-accessible
3. **Data Exfiltration**: Unauthorized access to sensitive documents
4. **Denial of Service**: Resource exhaustion attacks

#### Internal Threats
1. **Privilege Escalation**: Unauthorized access to admin functions
2. **Data Leakage**: Accidental exposure of sensitive information
3. **Configuration Errors**: Insecure system configurations
4. **Audit Bypass**: Circumventing logging and monitoring

#### Supply Chain Threats
1. **Dependency Vulnerabilities**: Third-party package compromises
2. **Build System Attacks**: Compromised development environment
3. **Container Security**: Insecure Docker images or configurations

## Security Controls

### Input Validation

#### File Upload Security
```python
# File type validation
ALLOWED_MIME_TYPES = [
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "text/plain",
    "text/csv"
]

# Size limits
MAX_UPLOAD_SIZE_MB = 100

# Content validation
def validate_pdf_structure(file_obj):
    """Validate PDF structure to prevent malformed files."""
    header = file_obj.read(5)
    if not header.startswith(b"%PDF"):
        raise SecurityError("Invalid PDF header")
```

#### Input Sanitization
- **SQL Injection Prevention**: Use SQLAlchemy ORM exclusively
- **XSS Protection**: Escape all user inputs in frontend
- **Path Traversal**: Validate all file paths and names
- **Command Injection**: No direct shell execution of user data

### Access Controls

#### Authentication (Future Phase)
```python
# Role-based access control
class UserRole(Enum):
    ADMIN = "admin"
    ATTORNEY = "attorney"
    PARALEGAL = "paralegal"
    READ_ONLY = "read_only"

# Document-level permissions
class DocumentPermission:
    user_id: str
    document_id: int
    can_read: bool
    can_edit: bool
    can_delete: bool
```

#### API Security
- **Rate Limiting**: Prevent abuse of API endpoints
- **CORS Configuration**: Restrict cross-origin requests
- **Content-Type validation**: Enforce expected content types
- **Request Size Limits**: Prevent resource exhaustion

### Data Protection

#### Data at Rest
```bash
# Database encryption (production)
DATABASE_URL=postgresql://user:pass@localhost/factuallm?sslmode=require

# File system encryption
# Recommend full-disk encryption on deployment systems
```

#### Data in Transit
```nginx
# HTTPS enforcement
server {
    listen 443 ssl http2;
    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers ECDHE-RSA-AES256-GCM-SHA384:ECDHE-RSA-AES128-GCM-SHA256;
}
```

#### Secrets Management
```bash
# Environment-based secrets
export SECRET_KEY="$(openssl rand -base64 32)"
export DATABASE_PASSWORD="$(vault kv get -field=password secret/db)"

# No secrets in code or configuration files
# Use .env files for local development only
```

### Process Security

#### PDF Processing Security
```python
# PyPDF security settings
def secure_pdf_parse(file_obj):
    try:
        # Limit memory usage
        reader = pypdf.PdfReader(file_obj, strict=False)
        
        # Validate page count to prevent memory bombs
        if len(reader.pages) > MAX_PAGES:
            raise SecurityError("PDF too many pages")
            
        # Disable JavaScript execution
        reader.decrypt("")  # Handle encrypted PDFs
        
    except pypdf.errors.PdfReadError as e:
        raise SecurityError(f"Invalid PDF: {e}")
```

#### OCR Security
```python
# Tesseract security
def secure_ocr(image_data):
    # Validate image format
    if not is_valid_image(image_data):
        raise SecurityError("Invalid image format")
    
    # Limit image size
    if len(image_data) > MAX_IMAGE_SIZE:
        raise SecurityError("Image too large")
    
    # Use subprocess with timeout
    result = subprocess.run(
        ["tesseract", "stdin", "stdout"],
        input=image_data,
        timeout=30,
        capture_output=True
    )
```

### Network Security

#### Default Configuration
```python
# Secure defaults
CORS_ORIGINS = ["http://localhost:3000"]  # Restrictive CORS
DEBUG = False  # Disable debug in production
API_HOST = "127.0.0.1"  # Bind to localhost only
```

#### Production Hardening
```yaml
# Docker security
security_opt:
  - no-new-privileges:true
read_only: true
user: 1000:1000
cap_drop:
  - ALL
```

## Audit and Monitoring

### Audit Logging
```python
class AuditLog:
    timestamp: datetime
    user_id: Optional[str]
    action: str
    resource_type: str
    resource_id: Optional[int]
    result: str  # success/failure
    details: dict
    ip_address: Optional[str]
```

### Security Events
- Document uploads and deletions
- Fact extractions and modifications
- Admin actions and configuration changes
- Authentication attempts and failures
- Suspicious activity patterns

## Phase 2 Security: Extraction Pipeline

### PII Protection in Provenance
**Challenge**: Extracted facts may contain sensitive PII in provenance quotes.

**Controls**:
- **Quote Length Limit**: Maximum 300 characters per provenance quote
- **PII Redaction**: Future enhancement to automatically redact SSNs, phone numbers
- **Selective Quoting**: Extract minimal context needed for verification

```python
def create_provenance(text: str, span_start: int, span_end: int, 
                     document_id: str) -> Dict[str, Any]:
    # Expand context but limit total quote length
    context_start = max(0, span_start - 20)
    context_end = min(len(text), span_end + 20)
    quote = text[context_start:context_end].strip()
    
    # Enforce 300-character limit
    if len(quote) > 300:
        quote = quote[:297] + "..."
    
    return {
        "document_id": document_id,
        "span_start": context_start,
        "span_end": context_end,
        "quote": quote  # ≤300 chars
    }
```

### Extraction Security Boundaries
**Local Processing**: All extraction happens locally without external API calls
- spaCy models run locally
- No data sent to cloud NER services
- Temporal parsing uses local dateparser library
- Rule-based extraction with deterministic patterns

**Input Validation**: Extraction pipeline validates all inputs
- Text length limits to prevent memory exhaustion
- Span boundary validation to prevent index errors
- Confidence thresholds to filter low-quality extractions

### Entity Canonicalization Security
**Privacy Risk**: Entity linking could reveal sensitive connections

**Mitigation**:
- Conservative canonicalization (exact matches only initially)
- No external entity resolution services
- Manual review required for entity merging
- Audit trail for all canonicalization decisions

### Fact Confidence and Quality Control
**Security by Accuracy**: High-confidence extractions reduce attack surface

**Controls**:
- Minimum confidence thresholds (typically 0.7+)
- Property-based testing ensures extraction consistency
- Golden file validation prevents regression
- Manual review workflow for low-confidence facts

### Monitoring Alerts
- Multiple failed login attempts
- Large file uploads
- Unusual API usage patterns
- System resource exhaustion
- Error rate spikes
- Extraction pipeline failures
- Anomalous entity/fact patterns
- Timeline query performance issues

## Incident Response

### Security Incident Types
1. **Data Breach**: Unauthorized access to documents
2. **Malware Detection**: Malicious files uploaded
3. **System Compromise**: Unauthorized system access
4. **Data Corruption**: Integrity failures

### Response Procedures
1. **Immediate Containment**: Isolate affected systems
2. **Assessment**: Determine scope and impact
3. **Notification**: Inform stakeholders per legal requirements
4. **Recovery**: Restore systems and data from backups
5. **Post-Incident Review**: Update security controls

## Compliance

### Legal Requirements
- **Attorney-Client Privilege**: Maintain confidentiality
- **Work Product Doctrine**: Protect attorney work product
- **Data Breach Notification**: State-specific requirements
- **Record Retention**: Legal document retention requirements

### Industry Standards
- **NIST Cybersecurity Framework**: Identify, Protect, Detect, Respond, Recover
- **ISO 27001**: Information security management
- **SOC 2 Type II**: Service organization controls (if cloud-hosted)

## Secure Development Practices

### Code Security
```yaml
# Pre-commit hooks
repos:
  - repo: https://github.com/Yelp/detect-secrets
    hooks:
      - id: detect-secrets
        args: ['--baseline', '.secrets.baseline']
  
  - repo: https://github.com/PyCQA/bandit
    hooks:
      - id: bandit
        args: ['-r', 'app/']
```

### Dependency Management
```bash
# Security scanning
pip-audit --desc --format=json

# Automated updates for security patches
dependabot:
  - package-ecosystem: pip
    directory: "/backend"
    schedule:
      interval: weekly
    open-pull-requests-limit: 10
```

### Testing Security
```python
def test_sql_injection_protection():
    """Test that SQL injection attempts are blocked."""
    malicious_input = "'; DROP TABLE documents; --"
    response = client.get(f"/passages?q={malicious_input}")
    assert response.status_code == 200
    # Verify no SQL injection occurred

def test_file_upload_validation():
    """Test that malicious files are rejected."""
    exe_file = b"MZ\x90\x00"  # PE executable header
    response = client.post("/ingest", files={"file": exe_file})
    assert response.status_code == 415
```

## Deployment Security

### Container Security
```dockerfile
# Multi-stage build to reduce attack surface
FROM python:3.11-slim AS builder
# ... build dependencies

FROM python:3.11-slim AS runtime
# Create non-root user
RUN useradd --create-home --shell /bin/bash app
USER app
WORKDIR /home/app

# Copy only necessary files
COPY --from=builder --chown=app:app /app /home/app
```

### Environment Security
```bash
# Production environment variables
ENVIRONMENT=production
DEBUG=false
SECRET_KEY="${VAULT_SECRET_KEY}"
DATABASE_URL="${VAULT_DATABASE_URL}"

# Disable unnecessary services
systemctl disable bluetooth
systemctl disable cups
```

### Backup Security
- **Encrypted Backups**: All backups encrypted at rest
- **Access Controls**: Limited access to backup systems
- **Regular Testing**: Verify backup integrity and restoration
- **Offsite Storage**: Secure offsite backup retention

## Security Updates

### Vulnerability Management
1. **Security Advisories**: Monitor CVE databases and security lists
2. **Dependency Updates**: Regular updates of all dependencies
3. **Patch Management**: Timely application of security patches
4. **Testing**: Thorough testing of security updates

### Communication
- **Security Mailing List**: Subscribe to security advisories
- **Incident Notifications**: Immediate notification of security issues
- **Update Schedule**: Regular maintenance windows for security updates

## Future Security Enhancements

### Phase 2 Additions
- Multi-factor authentication
- Role-based document access controls
- Advanced audit logging and analysis
- Automated security scanning

### Phase 3 Additions
- End-to-end encryption for sensitive communications
- Advanced threat detection and response
- Zero-trust network architecture
- Secure multi-tenant operations

## Phase 3 Security: Chat and Admin Controls

### Chat Refusal Policy

**Evidence-Based Responses Only**:
- **Minimum Evidence Threshold**: Require k≥4 supporting citations by default
- **No Speculation**: Refuse queries that cannot be grounded in available documents
- **Source Verification**: All answers must trace back to specific document spans
- **Refusal Messages**: Clear guidance on uploading relevant documents

**Query Refusal Examples**:
```python
# Insufficient evidence (< k citations)
"I cannot answer that because no supporting evidence was found in the available documents. Please ensure relevant documents have been uploaded and processed."

# Out-of-scope queries
"I can only answer questions based on the legal documents you have uploaded. I cannot provide general legal advice or information not contained in your documents."
```

### Citation Security Constraints

**Quote Length Limits**:
- **Maximum**: 300 characters per citation quote
- **PII Protection**: Automatic truncation prevents excessive sensitive data exposure
- **Context Preservation**: Ellipsis indicates truncated quotes

**Span Validation**:
```python
def validate_citation_spans(citation: Citation, document_text: str) -> bool:
    """Enforce citation span invariants."""
    # Bounds checking
    if citation.span_start < 0 or citation.span_end > len(document_text):
        return False
    
    # Consistency checking  
    extracted = document_text[citation.span_start:citation.span_end]
    if extracted != citation.quote:
        return False
        
    return True
```

### LLM Adapter Isolation

**Local-First Defaults**:
- **StubAdapter**: Deterministic responses for testing and air-gapped deployments
- **No External APIs**: Default configuration prevents data leakage
- **Environment Gating**: External LLM access requires explicit env vars

**Adapter Security**:
```python
def get_llm_adapter() -> LLMAdapter:
    """Get LLM adapter with security controls."""
    # Default to local stub
    if not settings.ENABLE_LLM:
        return StubAdapter()
    
    # External adapters require explicit opt-in
    if settings.LLM_PROVIDER == "ollama" and settings.ALLOW_EXTERNAL_LLM:
        return OllamaAdapter()
    
    # Fail safe to local processing
    return StubAdapter()
```

### Admin Security Controls

**Audit Trail Integrity**:
- **Immutable Logs**: Audit entries are append-only, cannot be modified
- **Complete Context**: Full before/after state capture for all changes
- **User Tracking**: IP address, user agent, and timestamp for accountability

**Admin Action Security**:
```python
def create_audit_entry(action: str, resource_id: int, old_values: dict, 
                      new_values: dict, request: Request) -> AuditLog:
    """Create secure audit log entry."""
    return AuditLog(
        timestamp=datetime.utcnow(),  # Server-side timestamp
        user_id=extract_user_id(request),  # From auth token
        action=action,
        resource_type="fact", 
        resource_id=resource_id,
        old_values=old_values,  # Full state snapshot
        new_values=new_values,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent")
    )
```

**Administrative Separation**:
- **Role-Based Access**: Future authentication will enforce admin-only endpoints
- **Action Validation**: Strict input validation on all admin actions
- **Confidence Bounds**: Confidence scores restricted to [0.0, 1.0] range

### Chat Data Protection

**Input Sanitization**:
- **Query Length Limits**: Maximum query length to prevent resource exhaustion
- **Parameter Validation**: Strict bounds on k parameter (1 ≤ k ≤ 10)
- **Content Filtering**: No injection attacks through query parameters

**Output Sanitization**:
- **Citation Validation**: All citations validated before inclusion in response
- **Graph Structure**: Reasoning graphs validated as valid DAGs
- **Error Handling**: No internal system details exposed in error messages

### Reasoning Graph Security

**Graph Structure Validation**:
```python
def validate_reasoning_graph(graph: ReasoningGraph) -> bool:
    """Validate graph meets security invariants."""
    # Node validation
    allowed_types = {"passage", "fact", "event"}
    for node in graph.nodes:
        if node["type"] not in allowed_types:
            return False
    
    # Edge validation (prevent cycles)
    if not graph.is_dag():
        return False
        
    # Reference validation
    node_ids = {n["id"] for n in graph.nodes}
    for edge in graph.edges:
        if edge["from"] not in node_ids or edge["to"] not in node_ids:
            return False
    
    return True
```

**Information Disclosure Prevention**:
- **Node Labeling**: Generic labels prevent sensitive data leakage
- **ID Prefixing**: Consistent ID format (p:, f:, e:) prevents enumeration attacks
- **Relationship Limits**: Graph size limits prevent information mapping attacks

### Deployment Security Hardening

**Environment Variables**:
```bash
# Chat security controls
CHAT_MAX_QUERY_LENGTH=1000
CHAT_MAX_CITATIONS=10
CHAT_EVIDENCE_THRESHOLD=4

# LLM adapter controls  
ENABLE_LLM=false
LLM_PROVIDER=stub
ALLOW_EXTERNAL_LLM=false

# Admin security
ADMIN_REQUIRE_AUTH=true
AUDIT_RETENTION_DAYS=2555  # 7 years for legal compliance
```

**API Security Headers**:
```nginx
# Additional headers for chat endpoints
add_header X-Content-Type-Options nosniff;
add_header X-Frame-Options DENY;
add_header X-XSS-Protection "1; mode=block";
add_header Content-Security-Policy "default-src 'self'";
```

### Compliance and Legal Requirements

**Audit Trail Requirements**:
- **7-Year Retention**: Audit logs retained for legal compliance
- **Tamper Evidence**: Cryptographic hashing of audit entries
- **Export Capability**: Audit data exportable for legal discovery
- **Access Controls**: Audit access restricted to authorized personnel

**Data Breach Response**:
- **Chat Logs**: No persistent storage of chat queries (stateless)
- **Citation Data**: Limited to document spans already in system
- **Admin Actions**: Full audit trail enables breach impact assessment
- **Recovery**: Fact confidence can be reset via admin resolution

This comprehensive security model for Phase 3 ensures that chat functionality maintains the same rigorous security standards as document ingestion and fact extraction, with particular emphasis on preventing data leakage, maintaining audit integrity, and enforcing evidence-based responses.