"""Tests for validation utilities."""

import pytest

from src.utils.validators import validate_azure_openai_endpoint
from src.utils.errors import ValidationError


def test_validate_azure_openai_endpoint_success():
    """Test successful Azure OpenAI endpoint validation."""
    valid_endpoints = [
        "https://test.openai.azure.com",
        "https://test.openai.azure.com/",
        "https://my-resource.openai.azure.com",
        "http://test.openai.azure.com",
    ]

    for endpoint in valid_endpoints:
        try:
            validate_azure_openai_endpoint(endpoint)
        except ValidationError:
            pytest.fail(f"Valid endpoint {endpoint} should not raise ValidationError")


def test_validate_azure_openai_endpoint_empty():
    """Test Azure OpenAI endpoint validation with empty string."""
    with pytest.raises(ValidationError, match="Azure OpenAI endpoint is required"):
        validate_azure_openai_endpoint("")


def test_validate_azure_openai_endpoint_whitespace():
    """Test Azure OpenAI endpoint validation with whitespace only."""
    with pytest.raises(ValidationError, match="Azure OpenAI endpoint is required"):
        validate_azure_openai_endpoint("   ")


def test_validate_azure_openai_endpoint_invalid_scheme():
    """Test Azure OpenAI endpoint validation with invalid scheme."""
    with pytest.raises(ValidationError, match="Endpoint must use http:// or https:// scheme"):
        validate_azure_openai_endpoint("ftp://test.openai.azure.com")


def test_validate_azure_openai_endpoint_missing_scheme():
    """Test Azure OpenAI endpoint validation with missing scheme."""
    with pytest.raises(ValidationError, match="Endpoint must include a scheme"):
        validate_azure_openai_endpoint("test.openai.azure.com")


def test_validate_azure_openai_endpoint_custom_domain():
    """Test Azure OpenAI endpoint validation with custom domain (should pass)."""
    # Custom domains are allowed, validation only checks URL format
    try:
        validate_azure_openai_endpoint("https://test.example.com")
    except ValidationError:
        pytest.fail("Custom domain should be allowed if URL format is valid")


def test_validate_azure_openai_endpoint_no_hostname():
    """Test Azure OpenAI endpoint validation with no hostname."""
    with pytest.raises(ValidationError, match="Endpoint must include a valid hostname"):
        validate_azure_openai_endpoint("https://")

