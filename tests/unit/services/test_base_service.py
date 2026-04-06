from unittest.mock import Mock

import app.occ_client as occ_module
from app.services.base import BaseService
from app.session import SessionContext


def test_base_service_uses_injected_client() -> None:
    session = Mock(spec=SessionContext)
    client = Mock()

    service = BaseService(session=session, client=client)

    assert service.client is client


def test_base_service_falls_back_to_global_client() -> None:
    session = Mock(spec=SessionContext)

    service = BaseService(session=session)

    assert service.client is occ_module.occ_client
