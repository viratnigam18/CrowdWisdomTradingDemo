"""Tests for the Apify data client."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from integrations.apify_client import ApifyDataClient


def test_apify_client_init():
    """Test that ApifyDataClient initializes without errors."""
    client = ApifyDataClient()
    assert client is not None
    assert client.client is not None
