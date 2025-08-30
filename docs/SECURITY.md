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

### Monitoring Alerts
- Multiple failed login attempts
- Large file uploads
- Unusual API usage patterns
- System resource exhaustion
- Error rate spikes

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

This security model provides a robust foundation for handling sensitive legal documents while maintaining usability and performance.