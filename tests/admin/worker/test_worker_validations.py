from datetime import date

import pytest
from pydantic import ValidationError

from app.models.worker import Worker
from app.core.utils import sanitize_id_string, format_display_id
from app.schemas.v1.worker import (
    WorkerBatchItem,
    WorkerCreateRequest,
)


class TestWorkerValidationHelpersUnit:
    """Unit tests for worker constraint validation rules."""

    def test_worker_name_too_short_raises_validation_error(self, valid_worker_payload):
        payload = valid_worker_payload.copy()
        payload["name"] = "A"  # Min length is 2
        with pytest.raises(ValidationError) as exc:
            WorkerCreateRequest(**payload)
        assert "name" in str(exc.value)

    def test_worker_cnic_not_13_digits_raises_validation_error(self, valid_worker_payload):
        payload = valid_worker_payload.copy()
        payload["cnic"] = "12345"  # Less than 13 digits for domestic
        with pytest.raises(ValidationError) as exc:
            WorkerCreateRequest(**payload)
        assert "13 numeric digits" in str(exc.value)

    def test_worker_cnic_with_letters_domestic_raises_validation_error(self, valid_worker_payload):
        payload = valid_worker_payload.copy()
        payload["cnic"] = "352021234567A"
        with pytest.raises(ValidationError) as exc:
            WorkerCreateRequest(**payload)
        assert "13 numeric digits" in str(exc.value)

    def test_worker_cnic_sanitization_success(self, valid_worker_payload):
        payload = valid_worker_payload.copy()
        payload["cnic"] = "35202-1234567-1"
        req = WorkerCreateRequest(**payload)
        assert req.cnic == "3520212345671"

    def test_foreign_worker_valid_id_success(self, valid_worker_payload):
        payload = valid_worker_payload.copy()
        payload["isForeign"] = True
        payload["cnic"] = "A12345678"
        req = WorkerCreateRequest(**payload)
        assert req.cnic == "A12345678"
        assert req.is_foreign is True

    def test_foreign_worker_invalid_id_raises_validation_error(self, valid_worker_payload):
        payload = valid_worker_payload.copy()
        payload["isForeign"] = True
        payload["cnic"] = "AB-12"  # After sanitize becomes 'AB12' which is 4 chars (< 5)
        with pytest.raises(ValidationError) as exc:
            WorkerCreateRequest(**payload)
        assert "5 to 30 alphanumeric characters" in str(exc.value)

        # Test string too short directly from Field constraint (< 5 chars before sanitize)
        payload["cnic"] = "AB"
        with pytest.raises(ValidationError) as exc_short:
            WorkerCreateRequest(**payload)
        assert "at least 5 characters" in str(exc_short.value)

    def test_missing_required_fields_raises_validation_error(self):
        with pytest.raises(ValidationError) as exc:
            WorkerCreateRequest(name="Test")
        error_str = str(exc.value)
        assert "cnic" in error_str
        assert "departmentPublicId" in error_str
        assert "dateOfJoining" in error_str

    def test_worker_model_validator_domestic_invalid_cnic(self, sample_worker_document):
        sample_worker_document.cnic = "123"
        sample_worker_document.is_foreign = False
        with pytest.raises(ValueError) as exc:
            sample_worker_document.validate_worker_identification()
        assert "must be exactly 13 digits" in str(exc.value)

    def test_worker_model_validator_foreign_valid(self, sample_worker_document):
        sample_worker_document.cnic = "P987654321"
        sample_worker_document.is_foreign = True
        sample_worker_document.validate_worker_identification()
        assert sample_worker_document.cnic == "P987654321"

    def test_format_display_id_utility(self):
        assert format_display_id("3520212345671") == "35202-1234567-1"
        assert format_display_id("PASSPORT123") == "PASSPORT123"
        assert format_display_id("") == ""
        assert format_display_id(None) == ""

    def test_sanitize_id_string_utility(self):
        assert sanitize_id_string(" 35202-1234567/1. ") == "3520212345671"
        assert sanitize_id_string(" pass-123 ") == "PASS123"

    def test_batch_item_validation(self):
        item = WorkerBatchItem(
            name="Batch Worker",
            cnic="35202-1234567-1",
            is_foreign=False,
            date_of_joining=date(2024, 1, 1),
            department_public_id="dep_001",
        )
        assert item.cnic == "3520212345671"

    def test_batch_item_invalid_cnic_raises_error(self):
        with pytest.raises(ValidationError) as exc:
            WorkerBatchItem(
                name="Batch Worker",
                cnic="1234567890",  # Passes min_length=5 but fails 13-digit Pakistani CNIC rule
                is_foreign=False,
                date_of_joining=date(2024, 1, 1),
                department_public_id="dep_001",
            )
        assert "must be exactly 13 digits" in str(exc.value)

        # Test foreign invalid regex in batch item
        with pytest.raises(ValidationError) as exc_foreign:
            WorkerBatchItem(
                name="Batch Worker",
                cnic="A-1",  # Passes min_length=5 before sanitize? "A-1" is 3 chars, fails min_length
                is_foreign=True,
                date_of_joining=date(2024, 1, 1),
                department_public_id="dep_001",
            )
        assert "at least 5 characters" in str(exc_foreign.value)

        with pytest.raises(ValidationError) as exc_foreign_regex:
            WorkerBatchItem(
                name="Batch Worker",
                cnic="ABC-1",  # 5 chars -> sanitized to ABC1 (4 chars) -> fails regex
                is_foreign=True,
                date_of_joining=date(2024, 1, 1),
                department_public_id="dep_001",
            )
        assert "5 to 30 alphanumeric characters" in str(exc_foreign_regex.value)