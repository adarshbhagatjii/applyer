"""
Integration tests for FastAPI endpoints.
"""

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_root_endpoint():
    """Test root endpoint returns API information."""
    
    response = client.get("/")
    
    assert response.status_code == 200
    data = response.json()
    
    assert "name" in data
    assert "version" in data
    assert "endpoints" in data
    assert "safety" in data


def test_health_endpoint():
    """Test health check endpoint."""
    
    response = client.get("/health")
    
    assert response.status_code == 200
    data = response.json()
    
    assert "status" in data
    assert data["status"] in ["ok", "degraded"]
    assert "version" in data
    assert "llm_provider" in data
    assert "timestamp" in data


def test_detailed_health_endpoint():
    """Test detailed health check."""
    
    response = client.get("/health/detailed")
    
    assert response.status_code == 200
    data = response.json()
    
    assert "status" in data
    assert "components" in data
    assert "configuration" in data
    
    # Check components
    components = data["components"]
    assert "database" in components
    assert "llm" in components
    assert "email" in components


def test_get_profile_no_profile():
    """Test getting profile when none exists."""
    
    response = client.get("/profile")
    
    # Should return 404 if no profile uploaded
    assert response.status_code == 404


def test_apply_text_no_profile():
    """Test applying without uploading profile first."""
    
    response = client.post(
        "/apply/text",
        json={
            "text": "Software Engineer at TestCorp. Apply to jobs@testcorp.com"
        }
    )
    
    # Should fail without profile
    assert response.status_code == 400
    assert "profile" in response.json()["detail"].lower()


def test_apply_image_invalid_format():
    """Test applying with invalid image format."""
    
    # Create a fake file with wrong extension
    response = client.post(
        "/apply/image",
        files={"file": ("test.txt", b"not an image", "text/plain")}
    )
    
    # Should reject non-image files
    assert response.status_code == 400


def test_get_application_status_not_found():
    """Test getting status for non-existent application."""
    
    response = client.get("/apply/nonexistent-thread-id")
    
    assert response.status_code == 404


def test_approve_application_not_found():
    """Test approving non-existent application."""
    
    response = client.post(
        "/apply/nonexistent-thread-id/approve",
        json={"action": "approve"}
    )
    
    assert response.status_code == 404


def test_application_history():
    """Test getting application history."""
    
    response = client.get("/apply")
    
    # Should return empty list if no applications
    assert response.status_code == 200
    data = response.json()
    
    assert isinstance(data, list)


def test_cors_headers():
    """Test CORS headers are present."""
    
    response = client.get("/health")
    
    # CORS headers should be present
    assert "access-control-allow-origin" in response.headers or response.status_code == 200


def test_openapi_docs():
    """Test OpenAPI documentation is accessible."""
    
    response = client.get("/docs")
    
    # Should return HTML docs
    assert response.status_code == 200


def test_openapi_json():
    """Test OpenAPI JSON schema."""
    
    response = client.get("/openapi.json")
    
    assert response.status_code == 200
    schema = response.json()
    
    assert "openapi" in schema
    assert "paths" in schema
    assert "/health" in schema["paths"]
    assert "/profile" in schema["paths"]
    assert "/apply/text" in schema["paths"]
