import pytest
from rest_framework.test import APIClient


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def assignment_data():
    return {
        "first_term": "10.50",
        "second_term": "20.50"
    }
