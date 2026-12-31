from unittest.mock import patch

import pytest

from app import seed
from app.models import Role


def test_sample_password_comes_from_settings():
    with patch.object(seed.settings, "seed_admin_password", "from-settings-1"):
        assert seed._sample_password(Role.ADMIN) == "from-settings-1"


@pytest.mark.parametrize("role", list(Role))
def test_missing_sample_password_fails_with_clear_message(role):
    name = f"seed_{role.value.lower()}_password"
    with patch.object(seed.settings, name, None):
        with pytest.raises(RuntimeError, match=f"SEED_{role.value}_PASSWORD is not set"):
            seed._sample_password(role)
