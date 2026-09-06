from app.schemas.v1.auth import LoginRequest, UserSummary, LoginResponse
from app.schemas.index import UserRole, Status


class TestAuthSchemasUnit:

    def test_login_request_valid_instantiation(self, valid_login_payload):
        req = LoginRequest(**valid_login_payload)
        assert req.email == "jane.doe@example.com"
        assert req.role == UserRole.OPERATOR
        assert req.password == "SecurePassword123!"

    def test_user_summary_instantiation(self, mock_object_id):
        summary = UserSummary(
            id=mock_object_id,
            name="Jane Doe",
            email="jane.doe@example.com",
            role=UserRole.OPERATOR,
            status=Status.ACTIVE,
        )
        assert summary.id == mock_object_id
        assert summary.role == UserRole.OPERATOR

    def test_login_response_alias_serialization(self, mock_object_id):
        summary = UserSummary(
            id=mock_object_id,
            name="Jane Doe",
            email="jane.doe@example.com",
            role=UserRole.OPERATOR,
            status=Status.ACTIVE,
        )
        resp = LoginResponse(accessToken="mock_jwt_token", refreshToken="mock_refresh_token", user=summary)
        serialized = resp.model_dump(by_alias=True)
        assert serialized["accessToken"] == "mock_jwt_token"
        assert serialized["refreshToken"] == "mock_refresh_token"
        assert "access_token" not in serialized