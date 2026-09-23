import uuid
from functools import lru_cache
from bson.binary import Binary
from pymongo.encryption import Algorithm
from app.core.config import settings

@lru_cache(maxsize=16)
def get_csfle_schema_map(db_name: str) -> dict:
    dek_id_str = settings.DEK_ID
    if not dek_id_str:
        raise ValueError("DEK_ID environment variable is missing.")

    dek_uuid = uuid.UUID(dek_id_str)
    dek_binary = Binary.from_uuid(dek_uuid)

    def deterministic(bson_type="string"):
        return {
            "encrypt": {
                "keyId": [dek_binary],
                "bsonType": bson_type,
                "algorithm": Algorithm.AEAD_AES_256_CBC_HMAC_SHA_512_Deterministic,
            }
        }

    def random(bson_type="string"):
        return {
            "encrypt": {
                "keyId": [dek_binary],
                "bsonType": bson_type,
                "algorithm": Algorithm.AEAD_AES_256_CBC_HMAC_SHA_512_Random,
            }
        }

    return {
        f"{db_name}.workers": {
            "bsonType": "object",
            "properties": {
                # 1. CNIC: Deterministic to allow exact lookups & unique index
                "cnic": deterministic(bson_type="string"),

                # 2. Contact Number: Deterministic for exact lookups
                "contactNumber": deterministic(bson_type="string"),

                # 3. Address: Random for maximum security (no equality searches needed)
                "address": random(bson_type="string"),

                # 4. (Optional) Father/Husband Name:
                "fatherHusbandName": random(bson_type="string"),
            },
        }
    }