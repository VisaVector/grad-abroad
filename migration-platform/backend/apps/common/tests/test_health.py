from unittest.mock import patch

from django.db import OperationalError
from django.urls import reverse


def test_health_returns_ok(client, db):
    response = client.get(reverse("health"))

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_returns_503_when_database_is_down(client):
    with patch("apps.common.health.connection") as connection:
        connection.cursor.side_effect = OperationalError("down")
        response = client.get(reverse("health"))

    assert response.status_code == 503
    assert response.json() == {"status": "error"}


def test_health_rejects_unsafe_methods(client):
    assert client.post(reverse("health")).status_code == 405
