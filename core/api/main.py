"""
FastAPI Main Application - Secure API Gateway
Implements JWT authentication, rate limiting, and security middleware
"""

from fastapi import FastAPI, Depends, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
import logging
import yaml
from datetime import datetime, timedelta
from jose import JWTError, jwt
from passlib.context import CryptContext
from typing import Optional, Dict
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="VPS Security Framework API",
    description="Autonomous VPS Security and Management Platform",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

# Rate limiting
limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Security configuration
SECRET_KEY = "your-secret-key-change-in-production"  # Load from secure config
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()


# Load configuration
def load_config() -> Dict:
    """Load system configuration"""
    try:
        config_path = Path("/opt/vps-security-framework/config/main.yaml")
        with open(config_path, 'r') as f:
            return yaml.safe_load(f) or {}
    except FileNotFoundError:
        return {}


config = load_config()


# Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://localhost:8443"],  # Configure in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["*"],  # Configure specific hosts in production
)


# Security middleware for SQLi/XSS protection
@app.middleware("http")
async def security_middleware(request: Request, call_next):
    """Custom security middleware"""
    # Check for common attack patterns
    dangerous_patterns = [
        "union select",
        "' or '1'='1",
        "<script>",
        "javascript:",
        "onclick=",
        "onerror=",
    ]

    # Check query parameters
    query_string = str(request.url.query).lower()
    for pattern in dangerous_patterns:
        if pattern in query_string:
            logger.warning(f"Suspicious request detected from {request.client.host}: {pattern}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid request"
            )

    response = await call_next(request)
    # Add security headers
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"

    return response


# Authentication functions
def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify password hash"""
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Create JWT access token"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)

    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> Dict:
    """Validate JWT token and return current user"""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        token = credentials.credentials
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
        return {"username": username}
    except JWTError:
        raise credentials_exception


# API Routes

@app.get("/")
@limiter.limit("10/minute")
async def root(request: Request):
    """Root endpoint"""
    return {
        "message": "VPS Security Framework API",
        "version": "1.0.0",
        "status": "operational"
    }


@app.get("/api/v1/health")
@limiter.limit("30/minute")
async def health_check(request: Request):
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat()
    }


@app.post("/api/v1/auth/login")
@limiter.limit("5/minute")
async def login(request: Request, username: str, password: str):
    """User login endpoint"""
    # In production, verify against database
    # For now, check against configured admin
    admin_email = config.get('system', {}).get('admin_email')

    if username != admin_email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password"
        )

    # Create access token
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": username},
        expires_delta=access_token_expires
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60
    }


@app.get("/api/v1/system/status")
@limiter.limit("20/minute")
async def system_status(request: Request, current_user: Dict = Depends(get_current_user)):
    """Get system status"""
    import psutil

    return {
        "cpu": {
            "percent": psutil.cpu_percent(interval=1),
            "count": psutil.cpu_count(),
        },
        "memory": {
            "total": psutil.virtual_memory().total,
            "available": psutil.virtual_memory().available,
            "percent": psutil.virtual_memory().percent,
        },
        "disk": {
            "total": psutil.disk_usage('/').total,
            "used": psutil.disk_usage('/').used,
            "free": psutil.disk_usage('/').free,
            "percent": psutil.disk_usage('/').percent,
        },
        "network": psutil.net_io_counters()._asdict(),
    }


@app.get("/api/v1/security/threats")
@limiter.limit("20/minute")
async def get_threats(request: Request, current_user: Dict = Depends(get_current_user)):
    """Get active security threats"""
    # This would connect to the threat detection system
    return {
        "active_threats": [],
        "blocked_ips": [],
        "recent_incidents": []
    }


@app.post("/api/v1/security/block-ip")
@limiter.limit("10/minute")
async def block_ip(
    request: Request,
    ip_address: str,
    reason: str,
    current_user: Dict = Depends(get_current_user)
):
    """Block an IP address"""
    # Implement IP blocking via CSF
    import subprocess

    try:
        subprocess.run(["csf", "-d", ip_address, reason], check=True)
        logger.info(f"Blocked IP {ip_address}: {reason}")
        return {"status": "success", "message": f"IP {ip_address} blocked"}
    except subprocess.CalledProcessError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to block IP: {str(e)}"
        )


@app.get("/api/v1/vulnerabilities")
@limiter.limit("10/minute")
async def get_vulnerabilities(request: Request, current_user: Dict = Depends(get_current_user)):
    """Get list of vulnerabilities"""
    # This would connect to the vulnerability scanner
    return {
        "total": 0,
        "critical": 0,
        "high": 0,
        "medium": 0,
        "low": 0,
        "vulnerabilities": []
    }


@app.get("/api/v1/cpanel/status")
@limiter.limit("20/minute")
async def cpanel_status(request: Request, current_user: Dict = Depends(get_current_user)):
    """Get WHM/cPanel status"""
    import os

    cpanel_installed = os.path.exists("/usr/local/cpanel/cpanel")

    return {
        "installed": cpanel_installed,
        "version": "N/A",  # Would query actual version
        "status": "running" if cpanel_installed else "not installed"
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        ssl_keyfile="/opt/vps-security-framework/config/ssl/key.pem",
        ssl_certfile="/opt/vps-security-framework/config/ssl/cert.pem",
        reload=False
    )
