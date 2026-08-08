from enum import Enum


class UserRole(str, Enum):
    ADMIN = "admin"
    DATA_ENTRY_OPERATOR = "data_entry_operator"


class Status(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"


class Gender(str, Enum):
    MALE = "male"
    FEMALE = "female"
    OTHER = "other"


class PoliceVerificationStatus(str, Enum):
    YES = "yes"
    NO = "no"


class WorkerStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"


class RateStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"


class ProductionStatus(str, Enum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    APPROVED = "approved"
    REJECTED = "rejected"


class PayrollStatus(str, Enum):
    DRAFT = "draft"
    GENERATED = "generated"
    FINALIZED = "finalized"


class PayrollItemStatus(str, Enum):
    GENERATED = "generated"
    ADJUSTED = "adjusted"