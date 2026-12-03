from services.test_service import TestService as MessageService


def test_build_message_without_name() -> None:
    result = MessageService(environment="test").build_message()

    assert result.message == "hello world"
    assert result.environment == "test"


def test_build_message_with_name() -> None:
    result = MessageService().build_message("Alice")

    assert result.message == "Hello, Alice!"
    assert result.environment == "development"
