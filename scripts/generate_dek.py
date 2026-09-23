# scripts/generate_dek.py
import asyncio
import base64
import os
import sys
from pymongo import AsyncMongoClient
from pymongo.asynchronous.encryption import AsyncClientEncryption
from dotenv import load_dotenv

load_dotenv()


def _get_master_key_bytes() -> bytes:
    """Decodes and validates the 96-byte master key from environment variables."""
    b64_key = os.getenv("MASTER_KEY_BASE64")
    if not b64_key:
        raise ValueError(
            "Missing MASTER_KEY_BASE64 environment variable. "
            "Please generate a 96-byte key and add it to your .env or Infisical."
        )

    try:
        master_key_bytes = base64.b64decode(b64_key.strip())
    except Exception as e:
        raise ValueError(f"Failed to decode MASTER_KEY_BASE64: {e}")

    if len(master_key_bytes) != 96:
        raise ValueError(
            f"Invalid master key length: Expected 96 bytes, got {len(master_key_bytes)} bytes."
        )

    return master_key_bytes


async def generate_or_get_dek(alt_name: str = "payroll-master-dek"):
    """
    Finds an existing DEK by its alias, or creates a new one using the 'local' KMS provider.
    """
    mongo_uri = os.getenv("DB_URI", "mongodb://localhost:27017")
    if not mongo_uri:
        raise ValueError("Missing DB_URI environment variable.")

    master_key_bytes = _get_master_key_bytes()
    kms_providers = {"local": {"key": master_key_bytes}}
    key_vault_namespace = "encryption.__keyVault"

    client = AsyncMongoClient(mongo_uri)
    key_vault_coll = client["encryption"]["__keyVault"]

    # Ensure the unique index exists on keyAltNames in the vault
    await key_vault_coll.create_index(
        "keyAltNames",
        unique=True,
        partialFilterExpression={"keyAltNames": {"$exists": True}},
    )

    codec_options = key_vault_coll.codec_options

    async with AsyncClientEncryption(
        kms_providers=kms_providers,
        key_vault_namespace=key_vault_namespace,
        key_vault_client=client,
        codec_options=codec_options,
    ) as client_encryption:

        # 1. Check if a key with this alt name already exists
        existing_key_doc = await client_encryption.get_key_by_alt_name(alt_name)
        
        if existing_key_doc:
            # existing_key_doc["_id"] is a BSON Binary (Subtype 4)
            existing_uuid = existing_key_doc["_id"].as_uuid()
            print(f"\n[i] A DEK with alt_name '{alt_name}' already exists.")
            print(f"    DEK_ID={existing_uuid}")
            print("    No new key created. You can use this DEK_ID in your configuration.\n")
            await client.close()
            return str(existing_uuid)

        # 2. Create a new Data Encryption Key (DEK)
        print(f"\n[+] Generating a new DEK with alt_name '{alt_name}'...")
        dek_binary = await client_encryption.create_data_key(
            kms_provider="local",
            key_alt_names=[alt_name],
        )

        clean_uuid = str(dek_binary.as_uuid())
        print("✅ New DEK generated successfully!")
        print(f"    DEK_ID={clean_uuid}")
        print("\n👉 Copy this DEK_ID and add it to your .env or Infisical dashboard.\n")

        await client.close()
        return clean_uuid


if __name__ == "__main__":
    # Allows passing a custom key name via command line: python scripts/generate_dek.py my-custom-dek
    target_alt_name = sys.argv[1] if len(sys.argv) > 1 else "payroll-master-dek"
    asyncio.run(generate_or_get_dek(target_alt_name))